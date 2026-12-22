# H26 · Evoluzione e sostituzione delle tecnologie

[Indice 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#alternative-condizionate) · [Contratti](../43-low-level-design/26-compatibilita.md) · [Fonti](23-26-evidenze.md#h26) · [Scenari](../43-low-level-design/23-26-accettazione.md#ac26) · [Revisione](../43-low-level-design/23-26-revisione.md#insieme)

**22 dicembre 2026 · Disegno.** Un aggiornamento non deve reinterpretare una promessa fatta alla persona. Per la lezione del sabato possono cambiare modello, libreria, processo e schema, mentre «solo questa occorrenza», la condizione sullo spazio e la pubblicazione nel pannello restano i limiti dell’incarico. Se la nuova versione non è in grado di rispettarli, Dante deve saper fermare solo quel percorso e spiegare cosa resta valido.

## Tre tempi che devono convivere

| Tempo | Cosa conserva Dante | Cosa impedisce |
|---|---|---|
| All’origine | Significato dell’intenzione, vista accettata, oggetto, vincoli, identità dell’effetto, versione del contratto e prove ammesse | Un campo aggiunto oggi cambia l’ampiezza del mandato di ieri. |
| Al momento dell’azione | Accesso e revoche correnti, scadenze, revisione del dato, capacità, destinatario, qualifica e limiti di costo | La vecchia versione resta una via per usare un potere ritirato. |
| Alla lettura successiva | Significato storico delle ricevute e stato attuale del proprietario, distinti, con minimizzazione corrente | Un nuovo modello ricostruisce un passato plausibile o mostra materiale poi ritirato. |

Le regole correnti possono restringere l’esecuzione. Una nuova regola più permissiva non estende da sola un mandato precedente. Se la compatibilità richiede di indovinare una scelta materiale, tornare alla persona mostrando cosa cambierebbe. Un semplice aggiornamento tecnico equivalente non giustifica un’altra conferma.

## Dove lo scambio è davvero economico

| Superficie | Impatto probabile | Strategia |
|---|---|---|
| Rendering, formattazione e proiezioni ricostruibili | Circoscritto finché il significato delle affermazioni e la riservatezza restano identici | Sostituzione locale, letture storiche e casi limite della superficie. |
| Modello, prompt, strumenti selezionabili e budget di contesto | Poco lavoro di schema può comportare ampia rivalutazione comportamentale | Composizione versionata e qualificata per capacità. Preservare confronto riproducibile e interruttore di arresto. |
| Recupero, vettori, ranking e stime | Dati derivati da ricostruire, occupazione temporanea, doppia manutenzione delle revoche | Nuova generazione parallela in lettura protetta, confronto e passaggio controllato. |
| Regole di autorizzazione, definizione di successo, bersaglio e cardinalità | Alto anche cambiando una sola enumerazione | Nuova versione semantica, equivalenza dimostrata o revisione specifica del mandato. |
| Stato durevole, identità di effetto, orchestratore, delega di invio, fornitore esterno | Molto alto quando restano lavori, tentativi e callback in volo | Un unico responsabile per istanza, trasferimento esplicito, conservazione dei riscontri e piano di uscita prima di aprire. |

**La scelta di base.** Confini logici stretti nel monolite, contratti del dominio, adattatori diretti e un solo responsabile dell’avanzamento. Si preservano esempi, lettori e procedure di trasferimento nei punti costosi. Eviterei un’interfaccia universale per qualunque motore immaginabile. Le capacità che non sono equivalenti vanno dichiarate esplicitamente, per esempio possibilità di interrogare una consegna incerta, filtrare prima del recupero o fissare un elemento nel piano.

## Le undici alternative del 41 rilette insieme

Tutte restano [condizionate](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#alternative-condizionate). La colonna del rientro è parte della scelta tecnologica. Se non è praticabile, il costo del passaggio va rivalutato prima di adottarla.

| Alternativa | Segnale che vale la spesa | Punto di ingresso e prova discriminante | Costo, conflitto e via di rientro |
|---|---|---|---|
| DBOS | Ripresa, scadenze e registrazione manuale dello stato dominano i difetti | H16, stesso incarico interrotto prima e dopo l’uscita, con C24 | Alto. Sostituire il responsabile sul perimetro scelto. Esaurire o trasferire le istanze, mai due cicli di ripresa sullo stesso effetto. |
| Temporal o Restate | Lavori lunghi distribuiti e versioni sovrapposte non sono più governabili con la base | H05/H16/H21. Verificare attese, aggiornamenti, replay, isolamento e costo di esercizio per singolo candidato | Molto alto. Alternative a DBOS come autorità dello stesso flusso. Conservare identità e ricevute Dante, fermare nuove assegnazioni e smaltire quelle già vincolate. |
| Timefold | Ripianificazioni frequenti superano tempi o instabilità ammessi dopo correzione della formulazione | H13 e protocollo C. Validator indipendente, elementi bloccati, tempo alla prima soluzione e stabilità | Medio se produce solo candidati. Tornare all’altro generatore. Nessun generatore può dichiarare necessità senza prova. |
| Archivio vettoriale dedicato | Carico, scala o isolamento compromettono gli accessi operativi | H10/H19/H20. Confrontare filtri, revoche, costo di aggiornamento e recupero dopo incidente | Medio-alto. Proiezione ricostruibile. Ritornare alla generazione locale valida, smettere di alimentare la remota e verificarne il ritiro. |
| HNSW o IVFFlat | L’esatto supera il tempo utile | H10. Confronto con vicini esatti sul medesimo perimetro autorizzato, partizioni rare e correzioni | Medio. È una scelta di indice distinta dalla scelta dell’archivio. Tornare all’esatto se sostenibile o dichiarare copertura ridotta. |
| Cedar | Politiche replicate divergono fra servizi | H15/H20. Doppia valutazione senza duplice autorizzazione, confronto di dinieghi, condizioni mancanti e revoche | Alto. Un decisore effettivo. Rientro solo con regole attuali equivalenti. Vietato unire i permessi dei due sistemi. |
| Routing appreso | Errori recuperabili e risparmio netto dimostrabili per classe | H18/H22 e protocollo A. Ordinare i soli percorsi già ammessi, includere costo del secondo tentativo | Medio. Ripristinare regole esplicite. Un punteggio non crea un’autorizzazione. |
| LiteLLM | Adattatori duplicano responsabilità e producono divergenze concrete | H18/H22. Ispezionare instradamento reale, tentativi del client e del proxy, prezzi, dati e gestione dell’ignoto | Medio-alto. Un solo responsabile dei ritentativi. Riprendere adattatore diretto qualificato soltanto per nuove uscite lecite. |
| vLLM o SGLang | Server e carico concorrente richiedono un diverso servizio di inferenza | H18/H21. Stesso modello materiale ove possibile, memoria, isolamento, latenza in coda, annullamento e capacità | Medio-alto. Tempi del PC non qualificano il server. Svuotare richieste avviate e ripristinare servizio compatibile. |
| Predittore personale appreso | Dati consentiti, confrontabili e miglioramento delle decisioni rispetto alle statistiche | H11/H12. Validazione temporale, scelte libere, effetto della proposta stessa e costo degli errori per persona | Medio-alto. Sospendere stime, invalidare derivazioni e tornare alle regole. Nessuna promozione automatica a memoria esplicita. |
| Grafo dedicato | Percorsi lunghi realmente necessari e limiti dimostrati del relazionale | H09/H10/H19. Cancellazione di un nodo, percorsi indiretti vietati, identità e spiegabilità di ogni relazione | Alto se diventa proprietario. Preferire proiezione derivata, ricostruire dal dominio e ritirare indici e collegamenti. |

## Cosa si può combinare

Un archivio dedicato e un indice approssimato affrontano due problemi diversi. Un gateway può coesistere con un servizio di inferenza locale, purché restino osservabili la destinazione effettiva e un solo limite di tentativi. Un decisore di permessi può restringere le opzioni che un router ordina. Una ricerca veloce può proporre un piano e un verificatore indipendente può respingerlo. Per attribuire un miglioramento cambiare un elemento per volta quando possibile.

Viceversa due scheduler possono convivere solo su insiemi disgiunti o mediante consegna esplicita di responsabilità. Due motori di regole in osservazione non concedono entrambi diritti. Due indici non autorizzano l’unione indiscriminata dei risultati. Un secondo modello in ombra riceve davvero dati, consuma davvero risorse e non acquisisce mai diritto di eseguire.

## Criterio di uscita dal disegno

Il [riesame orizzontale](architettura-integrata.md) e il [piano 44](../../../workstreams/44-implementation-plan/README.md) collegano le dipendenze a una fotografia della base, ai limiti per capacità e all’ordine delle migrazioni. Al B00 verificare il ramo effettivo e l’ultima via sicura di rientro. Il completamento della prima stesura H01–H26 non promuove automaticamente la base candidata, non ritira il 41 e non apre le undici alternative.
