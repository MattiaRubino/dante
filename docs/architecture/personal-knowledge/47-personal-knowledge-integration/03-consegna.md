# 47.3 · Decisioni e incorporazione nel piano unico

[Inventario](01-inventario.md) · [Matrice](02-raccordo.md) · [Specifiche](../46-personal-knowledge-lld/README.md)

**Integrazione documentale nel candidato.** Il [44](../../../workstreams/44-implementation-plan/README.md) resta l’unico piano operativo. La [mappa aggiornata](07-revisione.md) distingue la ricollocazione dei contratti già vigenti dalle estensioni proposte. Per queste ultime la pubblicazione delle specifiche non decide le opzioni di prodotto né avvia l’implementazione.

La [guida per Codex](04-guida-codex.md) dettaglia i punti di intervento e le evidenze per i tre ingressi. La predisposizione del contratto degli strumenti non richiede la realizzazione dei Mondi in questa fase.

## Decisioni da preservare

- Account → Profilo → Conoscenza personale e Account → Impostazioni → Memoria restano separati. Conservare accesso alla gestione senza chat originale e senza modello disponibile.
- La persona è collegata all’account. Una chat isolata limita lo scambio di sintesi. La pertinenza e l’ammissione delle informazioni personali sono valutate separatamente.
- L’analisi delle nuove informazioni ordinarie pertinenti segue i controlli in vigore. Niente acquisizione indiscriminata o retroattiva. L’attivazione di categorie sensibili richiede un percorso distinto.
- Mantenere separati dichiarazione dipendente, stima, adozione autonoma, conferma di un effetto e stato di un oggetto Temporal.
- L’autorità del dato resta al dominio. Nessun archivio generale di fatti, comando nativo ricostruito dal testo generato o riuso di dati personali per addestramento.
- Documenti importati, chat temporanea, integrazioni esterne e destinazioni aggiuntive rimangono fuori dalla presente attivazione. Nessuna dipendenza da funzioni future.

## Scelte di prodotto ancora aperte

| ID | Decisione e opzioni | Raccomandazione motivata | Se rinviata |
|---|---|---|---|
| D1 | Un orario corretto nel profilo deve poter vivere dopo la cancellazione della chat? Mantenere dipendenza, conversione implicita oppure adozione separata | Offrire «Salva come regola personale» con anteprima della sopravvivenza. Una semplice correzione resta dipendente. Evita che correggere un dato ne prolunghi a sorpresa la vita | Mantenere il candidato. Nessuna conversione |
| D2 | Quali nuove famiglie rendere durevoli e con quale gesto? | Prima competenze e pratica dichiarata con salvataggio manuale o proposta esplicita. Poi interessi e disponibilità di beni solo con un uso concreto e controlli equivalenti. Un episodio raccontato resta tale | Nessuna promozione di nuove famiglie |
| D3 | Un rifiuto di deduzione sulla fascia deve valere per attività, per famiglia o entrambi? | Conservare il controllo globale e valutare una seconda opzione mirata. In caso di conflitto prevale il divieto più ampio. Mostrare il perimetro prima del gesto | Mantenere globale. Vietata la migrazione automatica a un blocco più stretto |
| D4 | Quanto storico desidera poter conservare la persona per ogni nuova famiglia? | Separare validità e conservazione. Esporre scelta per famiglia con default motivato, esportazione e cancellazione. Quantificare finestre di recupero e obblighi prima dell’avvio | Nessun nuovo storico senza limite approvato |
| D5 | Quali funzioni giustificano il trattamento di categorie particolari? | Non aprire la raccolta dedicata finché finalità, accesso, ingresso spontaneo, fornitori, ritiro e valutazione professionale non sono definiti. La scelta di prodotto da sola non autorizza il trattamento | Funzione esclusa. Nessuna promessa di personalizzazione protetta |

## Impatto delle scelte D1–D5 se approvate

| Oggetto | 42 · Responsabilità | 43 · Contratti | 44 · Consegna nel candidato |
|---|---|---|---|
| D1 e origine | H05, H08, H09 e H15 rinviano a 45.1 e 45.2 per autonomia e gesto | C09-01–04, 13–16 e chat-home richiamano K01–04, K07, K09, K11 | B02/B03/B08, riaprire A e D e collegare PK07/08/22/23/33 |
| D2 e semantica dei dati | H09–H13 separano episodio, risultato, competenza e disponibilità. Il vocabolario comune vive nel 45 | C09-05–12 e contratti C10–13 consumano F02–04 e F09 tramite K02/04–06 | B08–11, aggiornare Dictionary, lettori e UI nello stesso incremento. PK01–06/09/20/21 |
| D3 e proposte | H11, H12, H14 e cicli richiamano il diritto al rifiuto | C09-09/12/14/15, C11 e C14 richiamano K06/08/09 | B10/B12 più varianti V31–50 pertinenti. PK14/15/32 |
| D4 e ritiro | H19, H23, H24, H26 rinviano a classi e responsabilità di 46.2 | C09-16/17, C19 e C23–26 legano K07–12 a rientro e ricostruzione | B05/B08/B09/B14, D/G/H, PK24–29/31 |
| D5 e trattamento | H08/H09/H15/H18/H20 mantengono lo scopo verificabile prima del trattamento | C09-03/12, C15/C18/C20 e dati-personali escludono destinazioni non qualificate | B01/B04/B08/B14, H e I. PK16–19/25/27/31 |

Il 45 governa significati e scelte di prodotto, il 46 i contratti comuni ai proprietari. Lasciare nel 43 gli adattamenti specifici della chat e dei consumatori AI. La matrice fotografa la provenienza delle decisioni. Gli stati aggiornabili delle prove rimangono esclusivamente nel registro del candidato.

## Sequenza da innestare nel 44

1. **B00 e B14 · riconciliare il punto di partenza.** Fissare SHA del prodotto, main, schema e decisioni approvate. Verificare differenze rispetto a e03d12949. Mappare ogni PK al test proprietario. Mantenere espliciti esclusioni e casi non eseguiti. Se cambia la semantica di H09, fermare il trasferimento della parte divergente.
2. **B01–05 · chiudere i contratti comuni.** Identità e scopo prima dell’acquisizione. Verificare lock e replay tra Home e profilo, revoca durante l’uso e rifiuto indipendente dal modello. Preservare i lettori di controllo esistenti. Uscita minima PK01/22/23/25/27/30/33.
3. **B08 · primo percorso verticale.** Scegliere una famiglia approvata con creazione e modifica manuali, vista di provenienza, consultazione per scopo, ritiro e spiegazione. Se D1 è approvata, verificare affiancati orario dipendente e regola autonoma. Altrimenti usare una preferenza di attività già adottabile, senza cambiare il destino degli orari. Vietato creare turni artificiali. Solo dopo collegare l’eventuale proposta conversazionale allo stesso comando. Uscita PK06–08.
4. **B08–09 · storico e ricostruzione.** Per F02/F03 solo dopo D2/D4. Predisporre tabelle tipizzate additive, revisioni, supporti, indice inverso e ritiro. Non derivare un livello da languages o migrare una frase mai ammessa. Confronto in sola lettura vecchio/nuovo per soggetto, dimensione, intervallo e permesso. Uscita PK02–04/13/24/26/28/29.
5. **B06/B09–12 · consumatori.** Riutilizzare disponibilità e scrittori qualificati. Separare proposta da comando, verificare ordini, filtri e disaccordi. Nessun effetto di adozione da un suggerimento. Riesaminare A–F e V31–50 per i produttori toccati. Uscita PK09–15/19–21/32.
6. **B13–14 · limite e consegna.** Dimostrare chiusura delle destinazioni non ammesse, ritiro, continuità, ripristino e controlli utente a modello spento. Per il percorso sensibile verificare soltanto l’interdizione finché D5 e le condizioni esterne restano aperte. Ricomporre A–I nella stessa revisione senza attribuire esiti reali a sostituti.

## Migrazione, arresto e ritorno

**Prima della modifica.** Inventariare lettori e scrittori, trigger, ruoli e copie. Definire quale versione comprende ogni divieto. Stabilire prima dell’attivazione una soglia di latenza e un budget di costo per compito. Nessuna tolleranza per accesso incrociato, effetto non autorizzato, riattivazione di esclusioni o perdita di adozioni.

**Espansione.** Schema compatibile in avanti e lettori in grado di rifiutare versioni ignote. Dati vecchi leggibili dal proprietario originale. Metadati nuovi solo per stati attestati. Se serve popolamento, lotti idempotenti con checkpoint per proprietario e nuova verifica della generazione prima del commit. I ritiri concorrenti vincono sul popolamento.

**Affiancamento.** Un solo scrittore autorevole. Costruire viste senza invocazioni esterne né effetti. Confrontare contenuto consentito, stato di indisponibilità, ordine, controprove, spiegazioni e cancellazioni. Non copiare testo privato nei rapporti. Una differenza inattesa impedisce la commutazione della famiglia coinvolta.

**Passaggio.** Abilitare la lettura per famiglia, scopo e versione. Prima di aprire scritture incompatibili bloccare i vecchi client che non possono conservare revisioni e divieti. Nessun cambio globale per il solo esito positivo di una famiglia.

**Arresto.** Congelare nuove acquisizioni interessate, mantenendo correzione, ritiro e controllo. Tornare al lettore precedente solo se rispetta tutti i ritiri e tutte le regole più recenti. In alternativa correggere in avanti. Prima della dismissione dimostrare assenza di lettori residui, recupero da copia precedente e bonifica dei derivati. Non usare il rollback del database come sostituto dell’oblio.

## Criterio di chiusura

Per singolo obbligo registrare nel 44 fonte, versione, stato, proprietario del dato, ingresso effettivo, consumatore, prova positiva e negativa, ambiente, regressione e primo limite. Distinguere codice assente, componente scollegato, prova mancante, sostituto, dipendenza esterna ed esclusione approvata. Il completamento del documento non modifica lo stato delle prove.
