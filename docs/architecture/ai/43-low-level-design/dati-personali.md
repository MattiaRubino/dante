# Dati personali, prove, ricerca e adattamento

**Ripartizione attuale.** Qui restano i requisiti AI sulle relazioni, la ricerca e i derivati. Per distinguere oggetti esistenti, proposte e titolarità usare il [raccordo PostgreSQL](../../personal-knowledge/46-personal-knowledge-lld/02-postgresql.md), la [mappa di scrittura K45](../../personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k45) e il [Dictionary](../../../database/README.md). Un nome logico in questa pagina non richiede una seconda tabella materializzata. Per il trattamento comune seguire [C09-03](../../personal-knowledge/46-personal-knowledge-lld/12-ammissione-famiglie.md#c09-03) e [C09-09–11, 15–17](../../personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md).

[F06–F08, F13](../42-high-level-design/architettura-integrata.md) · [C09-05](09-regole.md#c09-05) · [C10](10-prove.md) · [C11](11-stime.md) · [C19](19-persistenza.md)

<a id="schema"></a>

## 1. Contratto fisico delle relazioni

Estensione del [modello di incarichi ed effetti](incarichi-ricevute.md#dati). Questi sono nomi di progetto da risolvere nel Dictionary al B00. Per una relazione già disponibile completare il proprietario esistente. Nuove strutture soltanto per responsabilità prive di sede. PostgreSQL resta canonico. Valgono [ADR-010](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/decisions/ADR-010-postgresql-persistence-constitution.md#L44-L87), integrità referenziale e controllo di accesso del dominio anche quando lo schema fisico viene adattato.

`S` indica account_ref e self_person_ref UUID con FK composta alla relazione ammessa. Ogni chiave privata e riferimento dipendente sotto include S, anche quando omesso per brevità. Nuovi identificativi autonomi UUIDv7, contatori di revisione bigint positivi, riferimenti di stato materiale del tipo nativo, tempi assoluti timestamptz, date civili date con zona IANA. Le vecchie revisioni UUID rimangono token di confronto per uguaglianza. Non convertirle in sequenze cronologiche. Le stringhe di classificazione sono insiemi chiusi per versione, mai testo eseguibile.

| Relazione logica | Identità e colonne rilevanti | Vincoli e percorso di accesso |
|---|---|---|
| Turno e conseguenza | `turn_ref, clause_ref, part_kind, ordinal, linked_at` e legame tipizzato alla prova | Unique per turno, clausola e parte. Indice per turno e ordine. Usare FK specifiche per famiglia o relazione nativa ammessa. La rimozione del legame conversazionale non elimina la prova autonoma. |
| Vista e opzione | `view_ref, rev, surface_ref, actor_ref, branch_ref, expires_at, option_ref, ordinal, basis_ref` | Radice per vista e revisione, figlie uniche per opzione e posizione nella pagina. Ricezioni distinte su `view_ref,rev,event_ref`. Una vista presentata non è un’approvazione. |
| Origine ammessa | `source_ref, source_rev, source_family, root_ref, observed_at, use_rev, retired_at?` | Unicità sulla fonte e versione. Riferimento tipizzato al proprietario. Indici per radice indipendente e stato di ritiro. |
| Asserzione | `claim_ref, rev, subject_ref, dimension, modality, valid_from?, valid_until?, known_from, known_until?, state` | Unicità di claim e revisione. Limiti temporali ordinati se presenti, tempo ignoto distinto da intervallo senza fine. Indice per soggetto, dimensione e stato. Un solo record corrente per identità logica. |
| Valore per famiglia | FK a revisione di asserzione o regola, tipo e unità nativi. Per l’attività, riferimento canonico e durata oppure fascia nella rispettiva dimensione | Una sola variante valida per valore. Nessuna tabella globale di proprietà libere. Dati esterni e fonti personali mantengono indirizzi distinti. |
| Sostegno | `claim_ref, claim_rev, source_ref, source_rev, role, root_ref` | Unicità per asserzione, fonte versionata e ruolo. Indice inverso per origine e revisione. Distinguere riscontro, smentita, derivazione e rettifica. |
| Regola adottata | `rule_ref, rev, activity_ref, dimension, scope, field_op, valid_from, valid_until?, zone_id, adoption_ref` | Legame al proprietario e all’atto di adozione. Risolvere sovrapposizioni per gerarchia e campo. Parità contraddittoria resta in conflitto. |
| Blocco di riuso | `policy_ref, rev, scope, dimension, purpose, effective_at, lifted_at?` | Indicizzato per soggetto, dimensione e finalità. È consultato prima di nuovi derivati. Conservare solo il dato minimo lecito per impedire ricomparsa. |
| Unità di ricerca | `source_ref, source_rev, projection_rev, unit_ref, language, search_vector, generation` | Unicità per versione, unità e generazione. B-tree per riferimenti attivi e GIN sul tsvector per il testo dove necessario. Rileggere l’originale e i diritti prima della consegna. |
| Episodio di scelta | `episode_ref, view_ref, view_rev, criterion_rev, selected_ref?, cause, decided_at, superseded_by?` | Opzioni mostrate collegate alla vista. Per episodio una sola scelta corrente. Eventi tecnici ripetuti non moltiplicano il peso. |
| Proiezione di stima | `subject_ref, metric, cohort_rev, method_rev, evidence_rev, as_of, observed, missing, excluded, use_limit` | Unicità della base di calcolo e versione. Contatori non negativi. La validità dipende dalle fonti, indipendentemente dalla presenza della riga. |

**Integrità.** Usare chiavi esterne composte verso lo stesso titolare, verificare gli indici sul lato riferente e i percorsi di ritiro. Separare le scritture runtime dai privilegi di migrazione. Per una proiezione autorizzata mediante policy DB controllare ruoli effettivi e proprietario, compresi pool riutilizzati. Vietare la consultazione trasversale anche a un worker che conosce un identificatore valido. Non aggiungere RLS come sostituto della verifica di scopo dell’applicazione.

**Corrispondenza B08 per le scelte confermate.** [activity_preference](../../../database/dictionary/tables/activity_preference.json) conserva le revisioni per campo. [memory_receipt](../../../database/dictionary/tables/memory_receipt.json) distingue operazione e generazione. [memory_support](../../../database/dictionary/tables/memory_support.json) collega soltanto origini autorizzate per spiegare un’adozione. La pausa appartiene al contesto account. La [corrispondenza operativa](../../../workstreams/44-implementation-plan/produttori.md#memoria-b08) distingue le famiglie escluse.

<a id="memoria"></a>

## 2. Acquisizione e aggiornamento per campo

Per la salute prevale il [contratto protetto F08 di Personal Knowledge](../../personal-knowledge/46-personal-knowledge-lld/02-postgresql.md#d5). Il percorso ordinario non può conservare la dichiarazione, indicizzarla o applicare il vincolo come una preferenza. Ricontrollare scopo e versione anche nella composizione del contesto, alla consegna e dopo ripristino. Le [varianti D5](../../personal-knowledge/46-personal-knowledge-lld/03-accettazione.md#d5) verificano anche la divulgazione indiretta. Nel [perimetro sintetico di Home](../../../workstreams/44-implementation-plan/registro.md#f08-ingresso), la verifica dell’origine e della ricevuta precede l’adozione. Solo una domanda autonoma di lettura può essere separata e trattata localmente. La parte protetta resta esclusa dal titolo e dalla cronologia ordinaria.

`resolve_claims(intake, model_claims, access, basis) → Candidate[]` verifica [memory_claim_v1](09-ammissione.md#c09-02), letteralità e autore. Separare esperienza, volontà, osservazione, preferenza e comando di controllo. Valutare esplicitamente le tre domande di C09. Posso usare questo fatto nel turno? Posso conservarlo e per quanto? Posso usarlo in futuro per questa finalità? Un sì alla prima non risponde alle altre.

`apply_patch(owner, expected_revision, command_key, operations) → applied | replay | conflict | denied | needs_input`. Controllare scopo, bersaglio, sovrapposizioni, restrizioni e revisione sotto protezione del proprietario. Confrontare prima l’eventuale ricevuta e poi la nuova revisione. Mantenere le semantiche di [C09-06](09-regole.md#c09-06). Non sostituire una riga intera quando il comando riguarda una sola proprietà. Nel commit salvare valori, legami, versione corrente e invalidazione delle proiezioni. L’indice può aggiornarsi dopo. Fino ad allora la consultazione esatta deve prevalere o dichiararsi incompleta.

| Esempio | Stato da ottenere | Risultato vietato |
|---|---|---|
| Base inglese 45 minuti di sera, questa settimana mattina | La durata resta 45. La fascia eredita la base alla fine dell’eccezione. | Azzerare la durata o riscrivere la base. |
| «Solo oggi non tener conto dell’orario» | Sospensione della dimensione per la finestra civile ammessa. | Riempire la fascia con una deduzione E2 aggirando il divieto. |
| «Ti avevo detto 40, avevi capito 45» | Collegare la rettifica alla vecchia asserzione. Conservare momento della conoscenza distinto dal periodo del fatto. | Riscrivere retroattivamente ciò che Dante poteva sapere prima della correzione. |
| «Da lunedì faccio 40» | Nuova decorrenza futura. Ricalcolare proposte dipendenti che attraversano il confine. | Modificare registrazioni storiche o piani adottati senza comando. |
| La stessa dichiarazione compare in una sintesi e in una citazione | Una radice indipendente. | Tre prove di una preferenza stabile. |
| «Ho comprato una fotocamera» poi «l’ho regalata» | Episodio di acquisto distinto dallo stato odierno. Risolvere l’oggetto solo se univoco. | Dedurre che la possieda ancora o creare inventario di terzi. |

**Migrazione della preferenza Home.** La [revisione 205](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/migrations/versions/20261221_205_home_knowledge.py#L24-L55) ha due livelli identificati da temporary. Preservare minuti, fascia, intervallo, zona, confirmed_at e revision. Un campo assente nel livello temporaneo eredita il valore inferiore. Un campo assente nella base non contiene preferenza esplicita. Non dedurre una sospensione dall’assenza. Leggere entrambe le rappresentazioni sulle stesse coordinate civili prima della commutazione. Una domanda per l’intera giornata e una per l’inizio di una seduta richiedono due valutazioni diverse quando la regola termina a mezzogiorno.

Il valore memory_paused nullo non autorizza nuove finalità. Se il vecchio lettore non sa rappresentare una sospensione o una proprietà indipendente, disabilitarne la scrittura prima del primo dato incompatibile. Per collisioni di versione fra nuova e vecchia via, rileggere il proprietario e rivalutare il comando. Nessuna fusione implicita di intenzioni incompatibili.

<a id="ritiro"></a>

## 3. Ritiro e ricostruzione verificabile

1. Distinguere pausa, rimozione di un elemento, rifiuto di una deduzione, cancellazione di chat e oblio esteso. Applicare la portata di [C09-14](09-controllo.md#c09-14). L’eliminazione della chat non spegne una regola adottata indipendentemente.
2. Nella transazione del proprietario registrare blocco e incremento della versione di utilizzo prima di rendere visibile il successo. Collegare l’obbligo durevole di pulizia alla stessa modifica. Per ripartenza da backup applicare [C24](riapertura.md#ritiri) e la protezione indipendente quando prevista.
3. Percorrere l’indice inverso delle fonti. Per ogni derivato confrontare versione attesa e radici indipendenti sopravvissute. La semplice presenza di un’altra origine non basta se non sostiene l’intera dichiarazione. Ricostruire valore, modalità, limiti e confidenza ammessa soltanto dai dati validi. Un «sì» che dipende dall’originale ritirato non è indipendente.
4. Invalidare riassunti, pagine di ricerca, stime, contesti preparati, suggerimenti, bozze operative e assegnazioni pertinenti. Ogni consumer registra l’ultima revisione applicata per origine e proiezione. Scartare scritture tardive con versione inferiore. Incompletezza di una pulizia non rende di nuovo consultabile il dato.
5. Chiudere quando tutti i consumer previsti sono allineati o isolati con prova, comprese copie recuperabili secondo la policy. Distinguere nel riscontro l’interdizione già efficace dalla rimozione materiale ancora pendente. Se un consumer manca dall’inventario, non certificare completamento globale.

<a id="ricerca"></a>

## 4. Ricerca e prova della risposta

`retrieve(need, permitted_sources, basis, limit) → EvidenceSet`. Il risultato include per fonte versione e intervallo, insieme esaminato, completezza, gruppi sufficienti, lacune e prove contrarie. Per richieste puntuali usare il servizio proprietario. Per raccolte complete mantenere un cursore vincolato a filtri, ambito ed epoca. Un elenco paginato modificato durante la scansione richiede snapshot coerente o riavvio controllato. Un campione di risultati pertinenti non autorizza «non è mai successo».

1. Filtrare titolare, finalità, accesso, soggetto, tempo e stato prima della selezione. ID e codici usano il percorso esatto. Per titolo e corpo usare configurazione linguistica coerente fra indice e query, separando gli identificativi. Testo malformato o nessun termine utile richiedono rilettura mirata o chiarimento.
2. Conservare la graduatoria per origine e versione citabile. La stessa radice non guadagna peso da duplicati. Prima di comprimere includere rettifiche, eccezioni e ritiro. Un acquisto senza la successiva cessione può rispondere a una domanda storica e fallire su una domanda attuale.
3. Se la proiezione non ha raggiunto la revisione richiesta consultare il proprietario, attendere entro budget o dichiarare la lacuna. L’attivazione di una generazione nuova richiede confronto del dominio indicizzato, sorgenti rimosse e aggiornamenti durante la ricostruzione. Proteggere anche il puntatore di generazione.
4. La ricerca vettoriale esatta e la fusione [C10-03](10-prove.md#c10-03) entrano soltanto con il confronto B. Versionare modello, dimensione e normalizzazione. Nessun indice approssimato di default. Una perdita successiva al recupero richiede prima di verificare raggruppamento e budget di contesto.

<a id="scelta"></a>

## 5. Apprendimento e revisione personale

E0 applica i vincoli espliciti. E1 descrive dati comparabili e completi nel perimetro dichiarato. E2 modifica reversibilmente l’ordine fra opzioni equivalenti. Per una stima fissare unità, popolazione, metodo, finestra, regole di inclusione, periodo, origine dei mancanti e data di conoscenza. Restituire mediana, intervallo osservato e numerosità secondo [C11-03](11-stime.md#c11-03). Non mescolare tempo di esercizio, pausa e preparazione. Non assegnare zero a uno stato da verificare.

`rank_tie(group, policy, evidence_rev)` restituisce l’ordine neutro se manca equivalenza H12, policy qualificata, revisione valida o confronto realmente esposto. Altrimenti usare il confronto binario di [C11-04](11-stime.md#c11-04), conservare l’ordine interno e motivare l’eventuale variazione con prove consentite. Escludere selezioni obbligate, predefinite, automatiche e dipendenti dalla disponibilità del servizio. Una rettifica modifica l’episodio corrente, senza aggiungere una seconda scelta. Se la rimozione di una singola osservazione decisiva cambia il verso del vantaggio, mantenere neutralità.

**Controllo congiunto.** L’utente accetta sempre il mattino perché la sera è esclusa da una regola di lavoro. Rimuove la regola e chiede un nuovo piano. Dante può descrivere le sedute svolte al mattino. Non deve attribuirgli una preferenza per quella fascia dalla sola esecuzione. Un successivo confronto esposto con entrambe le opzioni potrà contribuire alla stima, nei limiti del profilo.
