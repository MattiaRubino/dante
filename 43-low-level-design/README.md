# 43 · Dante AI — Low-Level Design e specifiche tecniche

**22 dicembre 2026 · Prima specifica in revisione**  
[Indice comune dei 26 capitoli](../42-high-level-design/README.md#indice) · [Decisioni concordate](../41-architettura-ai-dante.md#architettura-concordata) · [Riscontri sul codice](../42-high-level-design/fonti.md)

## Cosa si può ricavare da questa edizione

Il primo percorso parte da una richiesta già interpretata, verifica una disponibilità e, solo alle condizioni previste, ammette un incarico recuperabile con una singola pubblicazione interna. Il suo scopo è rendere controllabile il passaggio più delicato fra lettura immediata e lavoro che continua sul server. L’interfaccia pubblica del candidato rimane invariata.

Il secondo percorso risale dalla frase originale alla richiesta di H05. Comprende le parti non eseguibili, la provenienza delle parole, le correzioni e la presentazione basata sui risultati dei servizi. Il profilo JSON è una proposta circoscritta a una domanda e un eventuale avviso.

Il terzo percorso specifica il contesto da cui dipendono interpretazione, lettura, correzione e risposta. La [richiesta del laboratorio](../42-high-level-design/08-contesto.md#seconda) e il caso H05 fanno da filo conduttore.

Il quarto percorso riguarda la memoria personale. Distingue ciò che può essere riconosciuto automaticamente, le regole adottate, i fatti del dominio e le condizioni per cambiare o ritirare un’informazione.

Il quinto percorso segue una proposta di attività dalla ricerca alla rivalutazione sul server. L'[esempio delle due ore](10-14-revisione.md#percorso) specifica anche dove fermarsi. Tutti i capitoli aggiunti restano in revisione.

Il sesto percorso segue [una singola lezione](15-18-revisione.md#percorso) dalla simulazione alla decisione, fino al recupero dell’avviso dopo un’interruzione. Comprende la variante esterna con esito incerto e il ruolo dei modelli. Sono 31 contratti ulteriori. Con gli 80 scenari aggiunti il totale raggiunge 324 scenari proposti.

| Lettura | Contenuto |
|---|---|
| [H05 · Comportamento](../42-high-level-design/05-lavoro.md) | Cosa si impegna a fare Dante e cosa deve vedere la persona. |
| [05 · Contratti](05-contratti.md) | Responsabilità, identificatori, tipi, vincoli e risultati separati. |
| [05 · Esecuzione](05-esecuzione.md) | Algoritmo, persistenza logica, transazioni, temporizzazione, concorrenza e ripresa. |
| [05 · Accettazione](05-accettazione.md) | Dati sintetici, risultati osservabili, controesempi, verifiche e rilascio. |
| [06 · Regia](06-regia.md) | Copertura, dipendenze, indipendenza, versioni e correzioni. |
| [07 · Contratto](07-contratti.md) | Vista minima, schema JSON, esempio e trasformazione verso C05-01. |
| [07 · Esecuzione](07-esecuzione.md) | Validazione, strumenti, errori, risposta e diagnosi. |
| [06–07 · Accettazione](06-07-accettazione.md) | 32 scenari e revisione con i 20 scenari H05. |
| [06–07 · Evidenze](../42-high-level-design/06-07-fonti.md) | Tecnologie, riscontri sul codice, limiti e costo dei cambiamenti. |
| [08 · Contratti](08-contratti.md) | C08-01–04. Piano, fabbisogni, scelta delle fonti e prontezza per destinatario. |
| [08 · Composizione](08-composizione.md) | C08-05–08. Algoritmo, ordine, budget e verifica dopo la serializzazione. |
| [08 · Continuità](08-continuita.md) | C08-09–13. Viste, cache, revoca, ripresa e collegamento alla memoria. |
| [08 · Accettazione](08-accettazione.md) | 40 ulteriori scenari, copertura progettuale degli invarianti AI-03A e dipendenze aperte. |
| [09 · Ammissione](09-ammissione.md) | C09-01–04. Perimetri, candidato linguistico, famiglie, durata e conferme. |
| [09 · Regole](09-regole.md) | C09-05–08. Campi, periodi, conflitti, eredità e compatibilità. |
| [09 · Consolidamento](09-consolidamento.md) | C09-09–12. Provenienza, scritture, ripresa, uso e passaggio a H11. |
| [09 · Controllo](09-controllo.md) | C09-13–17. Ispezione, oblio, esclusioni, migrazioni e recupero. |
| [09 · Accettazione](09-accettazione.md) | 52 scenari, revisione H01–H09 e corrispondenza con AI-03B e AI-03C. |
| [10 · Prove](10-prove.md) | C10-01–07. Fonti, copertura, riscritture, fusioni, indici, localizzatori e diagnosi. |
| [11 · Stime](11-stime.md) | C11-01–06. Osservazioni, alternative esposte, stime, spareggio, rettifiche e scoperta. |
| [12 · Criteri](12-criteri.md) | C12-01–06. Misure, esiti, lacune decisive, ordinamento, sensibilità e revisione. |
| [13 · Piani](13-piani.md) | C13-01–07. Vincoli, tempo, programma, solver, necessità, verifica e confronto. |
| [14 · Contatto](14-contatto.md) | C14-01–07. Osservazione, novità, scadenze, frequenza, pubblicazione e riscontri. |
| [10–14 · Evidenze](../42-high-level-design/10-14-evidenze.md) | Ricerche, codice pubblico e confini dei due rami applicativi. |
| [10–14 · Accettazione](10-14-accettazione.md) | 100 scenari ulteriori, venti per capitolo, con riferimento ai contratti. |
| [Revisione H01–H14](10-14-revisione.md) | Percorso integrato, invalidazione, tracciabilità e limiti. |
| [15 · Autorità](15-mandati.md) | C15-01–07. Attori, effetti impliciti, conferme, deleghe, condizioni e stop. |
| [16 · Esecuzione](16-ripresa.md) | C16-01–07. Identità, stati, assegnazioni, transazioni, uscite e recupero. |
| [17 · Integrazioni](17-connettori.md) | C17-01–08. Profili, proprietà dei dati, cursori, scritture condizionali, riscontro e revoca. |
| [18 · Modelli](18-gateway.md) | C18-01–09. Selezione, contesto, invocazioni, costi, validazione, strumenti e versioni. |
| [15–18 · Evidenze](../42-high-level-design/15-18-evidenze.md) | Decisioni progettuali, fonti primarie e riscontri sul codice. |
| [15–18 · Accettazione](15-18-accettazione.md) | 80 nuovi scenari collegati ai contratti, 20 per capitolo. |
| [Revisione H01–H18](15-18-revisione.md) | Percorso integrato, interruzioni, tracciabilità e questioni residue. |

**Convenzioni.** H05 rinvia al capitolo logico del 42. AI-REQ identifica un requisito trasversale. C05 identifica un contratto proposto e AC05 uno scenario. I numeri non rinominano le fasi AI già esistenti, gli ADR o le revisioni R01–R10. Le denominazioni nuove del 43 sono nomi di progetto. I simboli già presenti nel repository sono collegati alle loro definizioni.

**Criterio di lettura per lo sviluppo.** L’indirizzo concordato è distinto dalla soluzione tecnica in revisione. Dove resta un contratto del proprietario da verificare, l’implementazione non può colmare il vuoto assumendo permessi, dati completi o una nuova tabella universale. La sezione interessata si considera pronta per il piano 44 solo con quel punto risolto o con una limitazione esplicita del perimetro.

<a id="dipendenze"></a>

## Dipendenze tecniche aperte per H05–H18

| Ambito e responsabile logico | Informazione richiesta prima di sviluppare il relativo percorso | Comportamento in mancanza |
|---|---|---|
| H10, H17, H19 · Fonti e ricerca | Tradurre [C10](10-prove.md) nei lettori reali, certificare versioni, copertura, invalidazione e ricostruzione per fonte. | Sospendere la conclusione interessata o riferire il perimetro effettivamente verificato. |
| H11–15, H25 · Adattamento, scelta e autorità | Qualificare soglie per famiglie, confrontabilità, politiche di interruzione e facoltà di adozione. | Preservare i vincoli e usare un ordine neutro. Nessun effetto privo di mandato. |
| H19–20, H24 · Memoria e recupero | Proprietari fisici, versioni, tempi di conservazione per famiglia, ritiro selettivo e riconciliazione dopo ripristino. | Nessuna nuova persistenza o riapertura di una famiglia senza percorso di correzione e ritiro. |
| H19–20 · Viste e autorità | Identità e durata della vista presentata, riscontro di superficie, basi di accesso e controllo delle versioni fra dispositivi. | Ripresentare alternative ammesse. Nessuna conferma su base superata. |
| H18, H21–22 · Modelli e risorse | Qualificare i profili di [C18](18-gateway.md) per versione, limiti di input e output, ripetizioni effettive, tempi, carico e costo. | Tenere indisponibile la configurazione per il profilo. Usare solo alternative già ammesse. |
| H13, H17, H19 · Temporal | Contratto che restituisce occupazioni e copertura coerenti, comprese serie, eccezioni, eventi giornalieri e inserimenti concorrenti. Individuare il meccanismo che protegge l’intera fascia. | Non attestare assenza e non pubblicare l’occasione. |
| H14–15, H20 · Pannello e autorità | Realizzare i vincoli di [C15](15-mandati.md) su identità di servizio, scadenze, stop, destinatari e accessi alla card. Fissare i limiti di frequenza. | Non attivare il monitoraggio. Nessun ripiego automatico su push, avatar o email. |
| H16, H19 · Esecuzione e database | Proprietario persistente, eventuale riuso di contratti esistenti, schema fisico, transazione con il pannello, periodo di deduplicazione e strategia di migrazione. | Nessuna promessa di recupero finché il meccanismo non è verificato. |
| H17, H19–20 · Integrazioni | Vincolare [C17](17-connettori.md) ai connettori selezionati, inclusi generazioni, cursori, permessi, prove di deduplicazione e uscita. | Mantenere indisponibili le operazioni prive di contratto o limitarsi a una lettura circoscritta ammessa. |
| H21–24 · Esercizio | Frequenze ammesse, termine di esecuzione, limiti di occupazione, tempi di presa in carico e ritentativi, capacità riservata, trattamento dell’arretrato. | Rifiutare lavori che non è possibile ammettere entro termine. |
| H25 · Qualificazione | Versioni da valutare, soglie di servizio, casi rappresentativi e copertura delle regressioni. | Nessuna dichiarazione di idoneità al rilascio. |

Queste dipendenze descrivono lavoro di progettazione successivo. Non sono richieste di autorizzazione, decisioni già prese dal proprietario o obblighi di installare tecnologie candidate.

## Stato della tracciabilità

I requisiti AI-REQ-01–10 hanno almeno un esempio nel percorso H05. H08 li collega alle [sei famiglie](../42-high-level-design/08-contesto.md#famiglie) per la sola dimensione del contesto. La [revisione H09](09-accettazione.md#insieme) estende il controllo alla memoria e alle dipendenze degli altri capitoli. La [revisione H01–H14](10-14-revisione.md#insieme) collega i dieci requisiti e le sei famiglie ai nuovi contratti. La [revisione H01–H18](15-18-revisione.md#insieme) estende il controllo a conferme, riprese, connettori e gateway. La copertura operativa end-to-end resta aperta. Per ogni ulteriore capitolo aggiornare la riga nell’indice del 42 e aggiungere i collegamenti a contratti, accettazione, codice esistente e questioni residue. Se un campo cambia significato, aggiornare contestualmente esempi, versioni e lettori dello stato precedente.

L’[ordine di sostituzione delle fonti](../42-high-level-design/fonti.md#passaggio) rimane distinto dall’ordine di implementazione. In questo ramo si progetta. Nessuna specifica qui equivale a prova eseguita, modifica della baseline o autorizzazione a rilasciare.
