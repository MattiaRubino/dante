# 43 · Dante AI — Low-Level Design e specifiche tecniche

**22 dicembre 2026 · Prima specifica in revisione**  
[Indice comune dei 26 capitoli](../42-high-level-design/README.md#indice) · [Decisioni concordate](../41-architettura-ai-dante.md#architettura-concordata) · [Riscontri sul codice](../42-high-level-design/fonti.md)

## Cosa si può ricavare da questa edizione

Il primo percorso parte da una richiesta già interpretata, verifica una disponibilità e, solo alle condizioni previste, ammette un incarico recuperabile con una singola pubblicazione interna. Il suo scopo è rendere controllabile il passaggio più delicato fra lettura immediata e lavoro che continua sul server. L’interfaccia pubblica del candidato rimane invariata.

Il secondo percorso risale dalla frase originale alla richiesta di H05. Comprende le parti non eseguibili, la provenienza delle parole, le correzioni e la presentazione basata sui risultati dei servizi. Il profilo JSON è una proposta circoscritta a una domanda e un eventuale avviso.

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

**Convenzioni.** H05 rinvia al capitolo logico del 42. AI-REQ identifica un requisito trasversale. C05 identifica un contratto proposto e AC05 uno scenario. I numeri non rinominano le fasi AI già esistenti, gli ADR o le revisioni R01–R10. Le denominazioni nuove del 43 sono nomi di progetto. I simboli già presenti nel repository sono collegati alle loro definizioni.

**Criterio di lettura per lo sviluppo.** L’indirizzo concordato è distinto dalla soluzione tecnica in revisione. Dove resta un contratto del proprietario da verificare, l’implementazione non può colmare il vuoto assumendo permessi, dati completi o una nuova tabella universale. La sezione interessata si considera pronta per il piano 44 solo con quel punto risolto o con una limitazione esplicita del perimetro.

<a id="dipendenze"></a>

## Dipendenze tecniche aperte per H05–H07

| Ambito e responsabile logico | Informazione richiesta prima di sviluppare il relativo percorso | Comportamento in mancanza |
|---|---|---|
| H08–10 · Contesto e fonti | Vista autorizzata, origine e ordine di quanto presentato, limiti di esposizione, revoca e dati minimi per correggere un lavoro. | Chiarire il bersaglio o sospendere le parti che dipendono da un limite assente. |
| H18, H21–22 · Modelli e risorse | Configurazioni qualificate, vincoli effettivamente tradotti, decodifica, limiti di input e output, ripetizioni, tempo e costo. | Tenere indisponibile la configurazione per il profilo. Usare solo alternative già ammesse. |
| H13, H17, H19 · Temporal | Contratto che restituisce occupazioni e copertura coerenti, comprese serie, eccezioni, eventi giornalieri e inserimenti concorrenti. Individuare il meccanismo che protegge l’intera fascia. | Non attestare assenza e non pubblicare l’occasione. |
| H14–15, H20 · Pannello e autorità | Identità del servizio, durata e revoca del mandato, destinatario, accesso alla card, arresto, regole di frequenza e visibilità. | Non attivare il monitoraggio. Nessun ripiego automatico su push, avatar o email. |
| H16, H19 · Esecuzione e database | Proprietario persistente, eventuale riuso di contratti esistenti, schema fisico, transazione con il pannello, periodo di deduplicazione e strategia di migrazione. | Nessuna promessa di recupero finché il meccanismo non è verificato. |
| H21–24 · Esercizio | Frequenze ammesse, termine di esecuzione, limiti di occupazione, tempi di presa in carico e ritentativi, capacità riservata, trattamento dell’arretrato. | Rifiutare lavori che non è possibile ammettere entro termine. |
| H25 · Qualificazione | Versioni da valutare, soglie di servizio, casi rappresentativi e copertura delle regressioni. | Nessuna dichiarazione di idoneità al rilascio. |

Queste dipendenze descrivono lavoro di progettazione successivo. Non sono richieste di autorizzazione, decisioni già prese dal proprietario o obblighi di installare tecnologie candidate.

## Stato della tracciabilità

I requisiti AI-REQ-01–10 hanno almeno un esempio nel percorso H05. La loro copertura sugli altri cinque scenari di sistema resta aperta. Per ogni ulteriore capitolo aggiornare la riga nell’indice del 42 e aggiungere i collegamenti a contratti, accettazione, codice esistente e questioni residue. Se un campo cambia significato, aggiornare contestualmente esempi, versioni e lettori dello stato precedente.

L’[ordine di sostituzione delle fonti](../42-high-level-design/fonti.md#passaggio) rimane distinto dall’ordine di implementazione. In questo ramo si progetta. Nessuna specifica qui equivale a prova eseguita, modifica della baseline o autorizzazione a rilasciare.
