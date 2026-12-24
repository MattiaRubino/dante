# 45.3 · Fonti, alternative e limiti delle analogie

[Dominio](01-dominio.md) · [Specifiche](../46-personal-knowledge-lld/README.md) · [Inventario delle fonti interne](../47-personal-knowledge-integration/01-inventario.md)

Lettura del 23 dicembre 2026. Le pagine pubbliche descrivono modelli concettuali, prodotti o motori. Da una funzione visibile non si ricava lo schema privato dell’azienda. Le decisioni per Dante sotto indicate sono proposte. La consultazione non comprende prove di prestazione.

## Confronti che cambiano una decisione

| Evidenza pubblica | Principio utile | Controesempio o limite | Decisione proposta |
|---|---|---|---|
| [W3C PROV-DM](https://www.w3.org/TR/prov-dm/) distingue entità, attività, agenti, derivazione e invalidazione | Conservare radice e trasformazioni significative | Una catena corretta può avere una sola fonte errata. Due estratti non sono due prove | Linee di derivazione tipizzate, conteggio per origine indipendente, nessun obbligo di RDF |
| [W3C Verifiable Credentials 2.0](https://www.w3.org/TR/vc-data-model-2.0/) separa verifica e valutazione delle asserzioni | Emittente, soggetto, ambito e stato accompagnano il risultato | Documento autentico di partecipazione a B2 ≠ prova di competenza B2 | F03 conserva metodo e copertura. Nessun sistema di credenziali da installare ora |
| [HL7 FHIR R5 Observation](https://www.hl7.org/fhir/observation.html) distingue rilevazioni e contesto diagnostico | Verificare che una rilevazione non diventi uno stato duraturo per inerzia | Valore a T1 senza ulteriori dati | Conservare il modello D e la distinzione tra punto ed episodio. Nessuna adozione di FHIR o funzione clinica |
| [ChatGPT, controlli della memoria](https://help.openai.com/en/articles/8590148-memory-faq) documenta effetti distinti su memoria e conversazioni in base all’esperienza disponibile | Spiegare cosa resta dopo una pausa o una cancellazione | Una preferenza salvata separatamente e una frase legata alla chat hanno dipendenze diverse | Anteprima dell’effetto per oggetto. Applicare [D1](02-decisioni.md#d1) a tutte le informazioni già salvate, inclusi gli orari |
| [Notion AI Connectors](https://www.notion.com/help/notion-ai-connectors) descrive il rispetto dei permessi delle fonti | Riautorizzare prima di esporre un estratto | Indice aggiornato ieri, accesso revocato oggi | Il proprietario è autorità sulla visibilità. Niente nuova integrazione esterna |
| [Graphiti, codice e confronto del progetto](https://github.com/getzep/graphiti) tratta fatti temporali e invalidazione | Distinguere il mutamento reale dalla conoscenza acquisita dopo | «In ufficio» e «a casa» non sono una contraddizione risolvibile sostituendo l’ultimo arco | Due tempi in PostgreSQL. Considerare grafo derivato solo con quesiti a più passaggi dimostrati |
| [PostgreSQL 18, intervalli](https://www.postgresql.org/docs/18/rangetypes.html) e [sicurezza per riga](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) | Vincoli selettivi sulle sovrapposizioni e isolamento in profondità | Più testimonianze possono coesistere. Proprietario della tabella, ruoli privilegiati e vincoli referenziali richiedono attenzione | Esclusione solo su stati incompatibili. Verifiche anche con ruoli di servizio reali |
| [Regolamento UE 2016/679](https://eur-lex.europa.eu/eli/reg/2016/679/oj/ita), artt. 5–7, 9, 15–19, 25, 32 e 35 | Scopo, minimizzazione, sicurezza, diritti e valutazione del rischio | Un generico consenso alla memoria non decide da solo basi, condizioni per categorie particolari e obblighi ulteriori | Riesame legale e tecnico prima del trattamento interessato. Documentare separatamente base, condizione applicabile e valutazione della necessità di DPIA. Nessuna attestazione di conformità in questo studio |

## Continuità con gli studi di Dante

- [04b · modellazione della persona](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/04b-user-modeling-and-adaptive-learning.md) e [32 · adattamento](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/32-personal-adaptation.md) distinguono dati, previsioni e politiche. Un errore di previsione corregge il modello di stima, non la volontà della persona.
- [21 · fatti personali](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/21-personal-facts.md) separa l’episodio dalle sue interpretazioni. La fotocamera resta un caso linguistico, non un attributo del proprietario del progetto.
- [31 · ciclo della memoria](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/31-memory-lifecycle-review.md) motiva il controllo su ammissione, uso e ritiro. I derivati ricostruibili consentono l’oblio selettivo.
- [33 · prove delle preferenze](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/33-preference-evidence.md) richiede di distinguere una scelta da un vincolo di disponibilità. Il dato assente più importante può essere l’alternativa mai mostrata.

## Alternative riesaminate

| Scelta | Vantaggio reale | Costo o rischio | Criterio di riapertura |
|---|---|---|---|
| Aggiungere campi a Account | Minimo lavoro per un unico valore corrente | Un livello, una data e una fonte non rappresentano più abilità, revisioni e disaccordi | Solo per metadati intrinsecamente singoli con correzione già coperta |
| Tabella universale o JSON libero | Rapida estensione iniziale | Perde unità, soggetto, vincoli e autorità delle fonti. Contrasta con il modello D | Scartata come origine canonica. JSON versionato ammesso per controlli finiti |
| Copia completa degli eventi in archivio append-only | Riproduzione delle decisioni | Replica testo e dati ritirati, moltiplica gli obblighi di bonifica | Preferire riferimenti, versioni e ricevute minimali. Riaprire solo con analisi del ritiro |
| Analisi di tutta la cronologia a ogni domanda | Recupera dettagli non classificati | Cambia il significato di una revoca e moltiplica dati e costo | Ammissibile solo una ricerca richiesta, circoscritta e autorizzata. Vietata come recupero automatico di dati esclusi |
| Indice vettoriale o grafo autonomo | Richiamo semantico e percorsi complessi | Possibili risultati obsoleti, negazioni perse e doppioni | Misurare prima errori residui su casi equivalenti con ricerca tipizzata e lessicale. Un miglioramento di richiamo non compensa un solo riuso vietato |
| Proprietari tipizzati e vista per scopo | Riusa PostgreSQL, regole native e versioni | Richiede contratti di lettura coerenti e controllo di completezza | Scelta proposta. Prima ottimizzazione eventuale su proiezioni ricostruibili per famiglia |

## Quando servono misure nuove

Le evidenze pubbliche non decidono per Dante la soglia per dedurre un’abitudine, la durata utile di un’autovalutazione o l’opportunità di un promemoria. Congelare prima il comportamento dovuto. Confrontare poi su casi disgiunti per persona simulata e origine, includendo correzioni tardive, controprove e richieste in italiano e inglese. Misurare separatamente quante occasioni idonee vengono riconosciute, quante affermazioni sono indebite, quante domande erano evitabili, latenza e costo per risposta corretta. Nessuna soglia osservata su scelte di fascia si trasferisce a salute, capacità o possesso.
