# 47.2 · Riconciliazione funzionale

[Inventario](01-inventario.md) · [Decisioni e sequenza](03-consegna.md) · [Casi PK](../46-personal-knowledge-lld/03-accettazione.md)

Il confronto storico usa lo studio di origine. Per il lavoro corrente seguire il [registro del candidato](../../../workstreams/44-implementation-plan/registro.md). Nel confronto usare i documenti del candidato per le decisioni successive esplicite. Un esempio superato non modifica per implicito un requisito storico. Una proposta del 45 non modifica il contratto di implementazione finché non viene accettata.

## Raccordo fra interpretazione e adozione

Il [43](../../ai/43-low-level-design/regia-modelli.md#profili) governa la vista esterna e la riconciliazione delle parole. Il [46](../46-personal-knowledge-lld/12-ammissione-famiglie.md) governa ammissibilità, conflitto e persistenza. Nel [44](../../../workstreams/44-implementation-plan/registro.md#regia-profili) distinguere per ciascun ingresso il tentativo, il risultato verificato, l’effetto locale e la rilettura. Una preferenza di attività confermata dal riscontro sul testo non dimostra l’ammissione di altre famiglie né la composizione di ingressi diversi richiesta da K43.

## Raccordo applicativo per le letture della chat

Nel percorso [PK02](../46-personal-knowledge-lld/03-accettazione.md), la [ricerca per titolo](../../../../apps/backend/src/dante/modules/chat/timeline_titles.py) chiede al calendario personale orari verificabili. Ogni filtro richiede un riscontro distinto nello stesso titolo. Il titolo non attesta competenza, presenza o diritto di partecipare. Il [confronto dei corsi](../../../../apps/backend/src/dante/modules/chat/courses.py) conserva la responsabilità della sua vista operativa. Una lettura letterale non genera quella vista.

La [ripresa di un elenco](../../../../apps/backend/src/dante/modules/chat/clarification.py) può citare una proposta testuale del ramo corrente. Il [racconto di oggi](../../../../apps/backend/src/dante/modules/memory/narrative.py) può fornire un’intenzione e un orario per il turno. In entrambi i percorsi occorre una base ulteriore per costruire un dato personale stabile o eseguire un’azione. La precisazione di un regalo dipende dal permesso di usare l’episodio precedente. Resta separata dalla gestione generale del possesso in PK20.

[Prove e limiti correnti nel 44](../../../workstreams/44-implementation-plan/registro.md#verifiche-trasversali). La matrice e l’indice seguenti conservano la base di confronto dello studio.

## Matrice richiesta dal mandato

| Fonte, contratto e caso | Candidato e conseguenza per la persona | Divergenza o limite | Disposizione proposta e prova attesa |
|---|---|---|---|
| Provenance, H08–09, C09-02/13/16, AC09-05/45 · orario corretto | Il puntatore dipende dal turno originale, dal ramo e dalla fonte attiva. Archiviazione esclude dalla lettura. Ritiro elimina collegamenti. La correzione non emancipa la dichiarazione | Un nuovo parser può cambiare ciò che si legge. Lock e fonte assente possono apparire uguali | Applicare [D1](03-consegna.md#perimetro-operativo). Salvare il valore tipizzato. Ramo e ricevuta sorgente governano ingresso e accesso alla provenienza. Nessun secondo gesto. PK07/08/23/33 |
| Temporal Constraint, H13, C09-05–07 e AC09-17–23 · preferenza o serie | Le regole datate incidono su piani futuri. Esclusione di occupazione e preferenza di inizio distinte. Una durata non univoca richiede minuti | Il nuovo profilo non deve diventare scrittore alternativo della Timeline. Possibile richiesta ambigua o settimana con DST rifiutata | Mantenere Temporal per gli effetti. K03/05. PK09–13/21, zero mutazioni della serie per la sola preferenza. [PK123](07-revisione.md#serie-lunghe) vincola l’eventuale preferenza autonoma al suo bersaglio. Decidere in seguito se supportare segmenti multipli |
| Evidence, Criterion, H11–12, C09-09/11/15, AC09-31–34/40–42 · scelta libera | La fascia è suggerita solo su scelte qualificate e va adottata. Il rifiuto di deduzione sulle fasce ha ambito di famiglia nel candidato | Un ipotetico blocco per singola attività cambierebbe l’esperienza. La soglia non vale per altre famiglie | Conservare granularità attuale finché non approvata una modifica. K06/09, PK14/15/32. Nessun segnale aggiuntivo da riassunti |
| Modello D e TC-R29, H08/H10/H20, C09-12/14, AC09-10/38/39 · uso in un altro compito | Una chat isolata non scambia sintesi. Il dato personale pertinente resta regolato dal dominio. L’esclusione per risposta precede la selezione | Autorizzazione alla lettura non implica ordinamento, inferenza esterna o divulgazione. Due dati innocui insieme possono rivelare un dato protetto | K01/04/10, PK16/19/25/30. Verificare anche la graduatoria e la richiesta effettivamente inviata, a parità di resto |
| Observation e valutazione, H09/H11, C09-03/11 · livello di inglese | Profilo con lingue e risultati Temporal già distinti | Nessun contratto generale di livello dimostrato da quei due dati | F02/F03, K02/06. PK02–04. Eventuale nuova valutazione tipizzata separata da autovalutazione e pratica |
| TC-R20, H09, AC09-01–04 · acquisto e interesse | Il caso misto e la precisazione regalo sono gestiti su un perimetro ristretto | Superare il caso linguistico non dimostra uno storico dei beni o la disponibilità oggi | F04/F09, K02–05. PK05/20. Conservare il limite, estendere solo dopo scelta di prodotto |
| TC-R21–28 e privacy storica, H09/H20, AC09-10 · dato sensibile | Lo storico richiede cautela e scopo specifico. L’ammissione ordinaria non abilita la famiglia | Gestione della divulgazione spontanea, base, condizioni e ciclo di vita da qualificare già all’ingresso | Tenere esclusa l’attivazione. K01/04/09, PK16–19/31. Verificare anche contenuto di log, indici, telemetria e recupero |
| Reconciliation, H19/H24, C09-16/17, AC09-43–52 · perdita di fonte | Ritiro della chat e supporti già previsti. Il caso con attestazione autonoma ulteriore è parziale | Un backup o indice precedente può riproporre una fonte. Il registro di recovery di altre famiglie non dimostra la copertura dei controlli personali | K08–12, PK24–29/31. Identificare autorità indipendente per i ritiri prima di abilitare ripristino |

## Differenze fra gli studi e il candidato

- **42 H09.** La [decisione aggiornata](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/architecture/ai/42-high-level-design/09-memoria.md) esplicita conoscenza della persona nell’account, analisi ordinaria delle nuove informazioni pertinenti e separazione dalle sintesi. Il 45 ne conserva il significato. L’analisi automatica non implica adozione automatica di ogni frase.
- **43.** [Ammissione](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/architecture/ai/43-low-level-design/09-ammissione.md) e [controlli](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/architecture/ai/43-low-level-design/09-controllo.md) precisano il comportamento delle superfici e delle pause. Fra le 52 righe di [accettazione originarie](https://github.com/MattiaRubino/dante/blob/9a2610715ac33135242458800c04ca6fbe269514/43-low-level-design/09-accettazione.md) e le [correnti](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/architecture/ai/43-low-level-design/09-accettazione.md) la riga modificata è AC09-39. Ora circoscrive l’estrazione sospesa e verifica separatamente dichiarazioni dirette e divieti orari.
- **44.** La revisione e03d12949 censisce 17 contratti C09 ancora IN PROGRESS. Dei 52 casi AC09 risultano 46 VERIFIED entro i limiti descritti, 5 IN PROGRESS e 1 TODO. Nessuna percentuale di qualità o di implementazione deriva dai conteggi.
- **Differenza fra prova e capacità.** AC09-01 e 02 risultano progrediti rispetto al primo handoff B14. Non riaprire come mancanti i casi già dimostrati nello stesso perimetro. Riaprire il caso se cambia un produttore, una regola, la rappresentazione o la destinazione.

## Voci H09 aperte

| Caso | Perché non è chiuso | Condizione di rientro |
|---|---|---|
| AC09-05/45 | D1 supera la dipendenza degli orari dalla chat e amplia la verifica del ritiro | Provare le due cancellazioni indipendenti, prima e dopo rettifica, comprese concorrenza e riapertura. [Varianti D1](../46-personal-knowledge-lld/03-accettazione.md#d1) |
| AC09-09 | Caso locale di istruzione ostile distinto da un vero documento importato | Solo se si riapre l’importazione documentale, verificare che un testo esterno non adotti regole |
| AC09-12 | Conversazione temporanea rinviata | Nessuna nuova modalità. Se approvata, verificare zero promozioni differite |
| AC09-29 | Catena di doppia importazione non coperta dal singolo caso di sessione | Quando esiste il produttore, dimostrare un solo contributo per radice |
| AC09-43/44 | Programma e attestazione indipendente del docente incompleti | Provare perdita di ciascuna fonte e di quella decisiva. Distinguere orario leggibile e giudizio non più sostenibile |
| AC09-50 | Recupero locale distinto dalla custodia indipendente | Dimostrare interdizione prima della riapertura con perdita dell’host e copia anteriore |

## Indice delle prove da riusare

Ogni collegamento porta alla riga del registro sulla revisione esaminata. PK indica il primo confronto utile, non una sostituzione del criterio AC. Una prova su una lingua o fonte non si estende alle altre.

| Scenario | Contratti originari assegnati nel registro | Stato riportato | Confronto PK |
|---|---|---|---|
| [AC09-01](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L462) | C09-01, C09-02, C09-03 | VERIFIED | PK20 |
| [AC09-02](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L463) | C09-02 | VERIFIED | PK01 |
| [AC09-03](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L464) | C09-02, C09-11 | VERIFIED | PK20 |
| [AC09-04](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L465) | C09-01, C09-14 | VERIFIED | PK20 |
| [AC09-05](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L466) | C09-03, C09-04, C09-12 | VERIFIED | PK07 |
| [AC09-06](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L467) | C09-04, C09-10 | VERIFIED | PK09 |
| [AC09-07](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L468) | C09-02, C09-04 | VERIFIED | PK09 |
| [AC09-08](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L469) | C09-02, C09-03 | VERIFIED | PK01 |
| [AC09-09](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L470) | C09-02, C09-03 | IN PROGRESS | PK01 |
| [AC09-10](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L471) | C09-03, C09-12 | VERIFIED | PK16 |
| [AC09-11](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L472) | C09-01, C09-04 | VERIFIED | PK09 |
| [AC09-12](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L473) | C09-01, C09-03, C09-04 | TODO | PK30 |
| [AC09-13](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L474) | C09-05, C09-06, C09-08 | VERIFIED | PK10 |
| [AC09-14](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L475) | C09-06, C09-08 | VERIFIED | PK10 |
| [AC09-15](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L476) | C09-06, C09-14 | VERIFIED | PK10 |
| [AC09-16](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L477) | C09-06, C09-08, C09-14 | VERIFIED | PK10 |
| [AC09-17](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L478) | C09-06, C09-07 | VERIFIED | PK11 |
| [AC09-18](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L479) | C09-05, C09-07 | VERIFIED | PK09 |
| [AC09-19](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L480) | C09-07 | VERIFIED | PK07 |
| [AC09-20](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L481) | C09-05, C09-07 | VERIFIED | PK12 |
| [AC09-21](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L482) | C09-05, C09-07 | VERIFIED | PK12 |
| [AC09-22](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L483) | C09-05, C09-07 | VERIFIED | PK11 |
| [AC09-23](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L484) | C09-05, C09-08, C09-13 | VERIFIED | PK13 |
| [AC09-24](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L485) | C09-05, C09-08, C09-13 | VERIFIED | PK09 |
| [AC09-25](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L486) | C09-10 | VERIFIED | PK22 |
| [AC09-26](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L487) | C09-10 | VERIFIED | PK22 |
| [AC09-27](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L488) | C09-10 | VERIFIED | PK22 |
| [AC09-28](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L489) | C09-10 | VERIFIED | PK12 |
| [AC09-29](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L490) | C09-09 | IN PROGRESS | PK24 |
| [AC09-30](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L491) | C09-09 | VERIFIED | PK03 |
| [AC09-31](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L492) | C09-09, C09-12 | VERIFIED | PK14 |
| [AC09-32](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L493) | C09-11, C09-12 | VERIFIED | PK14 |
| [AC09-33](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L494) | C09-11 | VERIFIED | PK14 |
| [AC09-34](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L495) | C09-09, C09-12 | VERIFIED | PK32 |
| [AC09-35](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L496) | C09-10, C09-11, C09-17 | VERIFIED | PK28 |
| [AC09-36](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L497) | C09-11 | VERIFIED | PK25 |
| [AC09-37](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L498) | C09-14 | VERIFIED | PK30 |
| [AC09-38](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L499) | C09-12, C09-14 | VERIFIED | PK30 |
| [AC09-39](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L500) | C09-13, C09-14 | VERIFIED | PK30 |
| [AC09-40](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L501) | C09-15 | VERIFIED | PK15 |
| [AC09-41](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L502) | C09-15 | VERIFIED | PK15 |
| [AC09-42](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L503) | C09-15 | VERIFIED | PK15 |
| [AC09-43](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L504) | C09-16 | IN PROGRESS | PK24 |
| [AC09-44](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L505) | C09-16 | IN PROGRESS | PK24 |
| [AC09-45](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L506) | C09-16 | VERIFIED | PK08 |
| [AC09-46](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L507) | C09-14, C09-16 | VERIFIED | PK08 |
| [AC09-47](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L508) | C09-16 | VERIFIED | PK25 |
| [AC09-48](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L509) | C09-17 | VERIFIED | PK28 |
| [AC09-49](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L510) | C09-17 | VERIFIED | PK28 |
| [AC09-50](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L511) | C09-17 | IN PROGRESS | PK29 |
| [AC09-51](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L512) | C09-13, C09-17 | VERIFIED | PK31 |
| [AC09-52](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/workstreams/44-implementation-plan/registro.md#L513) | C09-13 | VERIFIED | PK26 |
