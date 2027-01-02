# 04 · Persistenza, concorrenza e sicurezza

[Indice](README.md) · [Dizionario](../../../../docs/database/dictionary/scope.json) · [Regole PostgreSQL](../../../../docs/development/backend-cp6-02-postgresql-persistence-constitution.md) · [Backend](../../../../apps/backend/README.md) · [Autenticazione](../../../../docs/architecture/access-auth-m5-persistence-api-contract.md)

## 1. Confine applicativo

Proposta per il backend modulare esistente. Prima della prima migrazione verificare i moduli e i servizi già disponibili nella revisione effettiva. I nomi seguenti sono logici. Non stabiliscono nuove tabelle, nuovi ruoli PostgreSQL o una tecnologia parallela.

| Strato | Responsabilità | Da impedire |
|---|---|---|
| Ingresso HTTP | Contratto tipizzato, sessione, CSRF sulle mutazioni browser, convalida della forma, traduzione degli errori | Fidarsi di account o capacità trasmesse dal client |
| Caso d'uso applicativo | Risolvere l'ambito, chiamare le politiche, orchestrare la transazione, produrre un esito | Commit separati di parti che devono essere atomiche |
| Regole di composizione | Appartenenza, identità, ordine, transizioni, vincoli e formati supportati | Dipendenza da componenti React, stato di chat o calcoli grafici in pixel |
| Accesso ai dati | Query delimitate, confronti di revisione, vincoli, blocchi e mapping | Ritorno di record completi a una vista che richiede solo un titolo |
| Adattatori dei titolari | Risoluzione tipizzata, conferma al titolare, validazione al momento dell'uso | Scrittura diretta in tabelle Temporal, memoria o altri domini |

Mantenere una sessione per operazione e una transazione esterna per il gruppo locale. Evitare transazioni lasciate aperte durante la conferma umana, una richiesta LLM o una chiamata remota. L'accesso a un record conferma l'esistenza tecnica, non il permesso di divulgarlo.

## 2. Modello logico incrementale

| Oggetto candidato | Quando serve | Vincolo da poter dimostrare |
|---|---|---|
| Mondo | V01 | Identità stabile nel perimetro autorizzato, nome valido, revisione, riferimento iniziale, stato e metadati indispensabili |
| Pagina | Prima pagina atomica proposta in V01, gestione in V02 | Appartenenza allo stesso Mondo e ambito. Ordine totale stabile. La pagina iniziale esiste al commit |
| Ricevuta di operazione | V01 | Ambito e chiave univoci, impronta dell'intento, stato e riferimento minimo. Valutare il riuso dell'infrastruttura già presente |
| Base di impatto | V01 | Conferma legata a oggetto, azione, revisione e dipendenze rilevanti. Persistenza solo se richiesta dal protocollo scelto |
| Disposizione e vista | V03 | Posizione primaria, ruolo, tipo, versione e parametri. Niente copie dei valori delle fonti |
| Legame | V04–V05 | Riferimenti e ruoli ammessi per la specifica vista. Una relazione con più ingressi esplicita la cardinalità |
| Informazioni native | V05 | Il produttore stabilisce forma, semantica, soggetto, esecuzione e revisione. Evitare una tabella universale dei valori |
| Assegnazione | Primo caso D | Versione di contenuto e riferimento all'occorrenza effettiva. Distinguere le eccezioni dalla serie |
| Derivato | V05 o V07 se necessario | Provenienza, periodo, grana, versione della formula e invalidazione. Preferire calcolo in lettura finché le misure lo consentono |

**Vincolo circolare della pagina iniziale.** Due alternative da valutare nell'LLD. Un riferimento composto differibile dal Mondo alla sua pagina, con appartenenza verificata al commit, consente ID preassegnati. Un attributo di pagina con unicità condizionata assicura al massimo una iniziale, ma da solo non ne garantisce l'esistenza. Preferire la prima se compatibile con le convenzioni del progetto. Verificare anche la cancellazione dell'intero aggregato e l'ordine delle migrazioni.

**Indici da giustificare con le query.** Elenco per ambito, stato, ordinamento e ID. Pagine per appartenenza e ordinamento. Unicità dell'operazione nel suo ambito. Ricerca inversa dei riferimenti per calcolo di impatto quando esistono legami. Provare la cardinalità reale e i piani di esecuzione prima di aggiungere indici specializzati. Nessuna unicità globale sul nome imposta per comodità tecnica.

## 3. Protocollo di scrittura

1. Ricavare sessione, attore, autorizzazioni e contesto. Controllare protezioni della richiesta. Validare tipo e versione. Non esporre differenze osservabili sui record di altri account.
2. Separare operationId dal riferimento tecnico della singola richiesta. La stessa intenzione conserva la chiave fra i ritenti. Costruire l'impronta da tipo, bersaglio, basi, contenuto normalizzato e decisioni che cambiano l'effetto. Escludere tempo di trasporto, focus e ID di tracciamento.
3. Nella transazione riservare la chiave nel perimetro corretto con un vincolo effettivo contro la concorrenza. Un controllo preliminare di sola lettura non basta. Chiave esistente e intento diverso producono conflitto. Stesso intento già terminato richiede verifica del diritto alla ricevuta prima di restituire l'esito.
4. Per un intento nuovo acquisire le basi interessate in ordine stabile, rileggere diritti e vincoli, confrontare revisioni e applicare l'intero gruppo. Il confronto deve restare valido fino al commit tramite aggiornamento condizionato o blocco coerente con tutti gli scrittori.
5. Registrare insieme revisione e riferimento di esito. Su eccezione prima del commit annullare gli effetti locali. Se il chiamante perde la risposta, riconciliare la stessa chiave. Non confondere il ritento già riuscito con un conflitto per revisione avanzata.
6. Dopo commit aggiornare le proiezioni pertinenti e rivalidare la visibilità. Un errore di rilettura non trasforma una creazione confermata in una richiesta da ripetere.

Una ricevuta di rimozione può richiedere un'autorizzazione separata all'esito minimo anche quando l'oggetto non è più leggibile. Se non è possibile verificare quel diritto, restituire un esito neutro senza titolo né dati precedenti. Durata di deduplicazione, rinnovo sessione e riconciliazione dopo riavvio sono contratti da fissare prima del rilascio del comando.

### Tracce concorrenti

| Sequenza concorrente | Invariante | Esito |
|---|---|---|
| A e B inviano lo stesso crea | Unicità di chiave e intento | Uno solo crea. Il secondo attende o riceve stato riconciliabile |
| A salva da r7, B salva da r7 dopo A | Revisione del Mondo | B conserva bozza e rilegge r8. Nessun ultimo scrittore implicito |
| Una rettifica del peso arriva mentre salvo il colore del grafico | Versioni indipendenti | Il colore non ripristina il vecchio peso. Rileggere la serie |
| Sposto V da A r12 a B r8, B passa a r9 | Atomicità tra composizioni nello stesso confine | V rimane in A. Nuova proposta su r12 e r9 |
| Due spostamenti incrociati A→B e B→A | Ordine globale di acquisizione | Stesso ordine per entrambi, rivalidazione, eventuale conflitto recuperabile |
| Dopo l'anteprima viene aggiunto un legame da C | Il perimetro cambia senza variare necessariamente A | Ricalcolare l'impatto. Rifiutare la vecchia conferma |
| Una fonte è revocata mentre si attende una risposta | Permesso corrente anche alla consegna | Scartare il contenuto tardivo e invalidare i derivati |

## 4. Rimozione senza perdita silenziosa

Il server separa struttura locale eliminabile, fonti che restano, risorse compromesse e impegni futuri che richiedono una decisione. La risposta presenta solo ciò che è autorizzato. Il riferimento di impatto non contiene un inventario leggibile di oggetti privati. Una conferma non è riutilizzabile per un altro account, un'altra azione o una diversa destinazione.

- Al calcolo raccogliere una base verificabile per i legami rilevanti. Il solo conteggio non basta se un riferimento è sostituito da un altro.
- Al commit proteggere anche l'inserimento concorrente di legami. Bloccare i soli record già trovati lascia scoperti i nuovi. Possibile soluzione locale, ogni mutazione del legame aggiorna una generazione comune per la risorsa interessata, verificata e bloccata nello stesso ordine dal comando di rimozione.
- Per un dominio remoto una rilettura isolata non garantisce atomicità. Richiedere un protocollo del titolare oppure limitare il comando alla struttura senza effetti esterni. Sospendere la rimozione se resterebbe un'attività futura priva del contenuto indispensabile.
- Se rimane un dato senza viste, proporre il recupero da Dati esistenti, raggiungibile anche prima di salvare un nuovo Mondo. La cancellazione dell'originale segue il processo del produttore. Recuperabilità, conservazione e cancellazione definitiva sono tre scelte diverse.
- In V01, finché esistono solo Mondi vuoti, la verifica resta piccola. All'introduzione della prima dipendenza estendere il calcolo e le prove nello stesso verticale. Se un tipo di dipendenza è sconosciuto, bloccare la parte distruttiva.

## 5. Sicurezza e ciclo delle versioni

| Minaccia | Difesa richiesta | Verifica |
|---|---|---|
| ID di un altro account in URL, pagina o collegamento | Ambito imposto su ogni query e verifica di appartenenza. Eventuale RLS come difesa aggiuntiva | Provare letture, scritture, conteggi, ricerca e ricevute con due account |
| Nome contenente markup o valori inattesi | Resa testuale, validazione server, oggetti chiusi e limiti concordati | Nessuna esecuzione di contenuti o caricamento di renderer da dati |
| Sessione cambiata con editor aperto | Separazione delle cache e invalidazione di bozze, selezioni e risposte | Logout, nuovo account, indietro e riapertura di una scheda sospesa |
| Formato futuro | Versione esplicita, rifiuto della modifica non interpretabile, aggiornamenti circoscritti | Un client precedente rinomina senza riscrivere elementi sconosciuti |
| Diagnostica con dati privati | Eventi tecnici minimi e classificati. Escludere testo, valori, token e corpi di richiesta | Esaminare errori, rete, log e tracce con dati sentinella |

Le migrazioni sono incrementali. Prima di pubblicare un nuovo lettore identificare formati esistenti e dati davvero persistenti. Estendere lo schema, provare lettura vecchia e nuova, migrare solo dati con corrispondenza verificata, confrontare e mantenere una via di ritorno in lettura. Rimuovere il vecchio formato solo dopo chiusura del periodo di compatibilità deciso. Mai ritoccare migrazioni applicate o usare le fixture come backfill.

Aggiornare Dictionary, mapping, riferimenti, OpenAPI e client generato solo quando il verticale cambia il relativo contratto. Una disattivazione temporanea del nuovo editor deve preservare le informazioni già scritte. Un ripristino dell'interfaccia precedente non equivale a un downgrade sicuro dei dati.
