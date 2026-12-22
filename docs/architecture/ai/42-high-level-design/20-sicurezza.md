# H20 · Sicurezza, identità e trasferimenti

[Indice 42](README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b12a) · [Contratti](../43-low-level-design/20-accesso.md) · [Fonti](19-22-evidenze.md#h20) · [Scenari](../43-low-level-design/19-22-accettazione.md#ac20) · [Revisione](../43-low-level-design/19-22-revisione.md#insieme)

**22 dicembre 2026 · Disegno.** Dante può imparare molto e agire in autonomia entro ambiti definiti. Una lettura utile per il calendario, il permesso di agire e il diritto di rivelare i dettagli a un modello o a un’altra persona sono decisioni diverse. Questo capitolo traduce [12A](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b12a), [12B](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b12b) e le direzioni 2.1–2.7 in responsabilità operative.

## L’avviso che rivela troppo

Sabato la fascia 11.30–12.40 si occupa. Una visita privata alle 12.35 impedisce lo spostamento. Il calcolo richiede l’intersezione e la regola di occupazione. Può bastare una risposta come «Gli ultimi cinque minuti si sovrappongono a un altro impegno». A seconda del destinatario, persino quei cinque minuti potrebbero essere eccessivi. Separare i dati necessari alla decisione dalle informazioni utili a spiegarla.

| Destinazione | Dato minimo proposto | Quando ridurre ancora |
|---|---|---|
| Verificatore Temporal | Intervalli, vincoli e identità tecniche necessarie sotto autorizzazione | Può restituire un verdetto riferito alla fascia senza esportare descrizioni o partecipanti. |
| Modello sul server | Solo la parte linguistica non risolta o una sintesi strettamente ammessa | Se il dominio sa rispondere, nessun invio al modello. Il processo locale ha comunque un proprio confine. |
| Eventuale provider esterno | Dati espressamente abilitati per quello scopo, progetto e funzione | In assenza della prova richiesta mantenere il calcolo sul server o ridurre il servizio. Anche una sintesi può essere identificativa. |
| Chat privata aperta | Esito e spiegazione secondo accesso corrente | Non mostrare dettagli di un altro calendario accessibile solo come disponibilità. |
| Pannello privato | Card rileggibile nel contesto autorizzato | Un titolo può già rivelare un dato sensibile. Aggiornare o ritirare anche anteprime, ricerca, conteggi e citazioni. |
| Futuro push o avatar | Segnale minimo o silenzio, secondo regola di superficie | Cambiare superficie richiede una nuova decisione. Un dispositivo bloccato o un messaggio vocale possono avere pubblico diverso. |

## Separare le identità fin dall’inizio

[Il contesto autenticato Dante](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/architecture/authenticated-dante-context.md#L11-L53) distingue account, sessione di accesso, Principal, persona e attore. Un incarico avviato ieri può essere eseguito oggi da un servizio senza che la persona sia collegata. Il servizio porta la propria identità tecnica, presenta un mandato ancora valido, risolve il soggetto e ricontrolla oggetto, strumento e destinatario. Non eredita una sessione browser salvata.

Propongo due percorsi distinti. Il percorso interattivo che richiede una sessione viva mantiene i vincoli del candidato. L'incarico autonomo ha un'ammissione separata e resta nell'inventario dei lavori. Logout, revoca di un dispositivo, stop dell'incarico, disabilitazione dell'account e ritiro di una singola connessione hanno conseguenze diverse. La [matrice C20-06](../43-low-level-design/20-accesso.md#c20-06) ne fissa i limiti iniziali.

## Sei punti in cui prendere una decisione nuova

Il candidato distingue già [contesto, uscita verso modelli, effetto e pubblicazione](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/apps/backend/src/dante/modules/intelligence/contracts/policy.py#L11-L24). Il disegno aggiunge acquisizione e ripresa del lavoro. Si tratta di due controlli di progetto ulteriori, da mappare esplicitamente nei contratti futuri.

1. **Acquisire.** Prima di importare, indicizzare o inferire una proprietà personale verificare fonte, scopo, classe e durata ammissibile.
2. **Comporre il contesto.** Prima di mostrare contenuti a un componente selezionare solo campi ammessi per quel consumatore. Anche embedding, classificatori, riordinatori e verificatori sono consumatori.
3. **Trasferire.** Appena prima dell’uscita confrontare il payload effettivo con destinazione, configurazione, trattamento e facoltà correnti.
4. **Applicare.** Il proprietario verifica ogni conseguenza nella propria operazione. La validazione dello schema del modello non conferisce autorità.
5. **Pubblicare.** Ricalcolare il contenuto ammesso per la superficie. L’autorizzazione di scrittura su una card non concede una futura lettura indiscriminata.
6. **Riprendere.** A ogni risveglio riesaminare mandato, revoche e riscontri già disponibili. Poi riapplicare gli altri controlli pertinenti. Una copia conservata dell’esito di ieri non basta.

## Come comporre le tecnologie

| Scelta | Beneficio trasferibile | Decisione proposta per Dante |
|---|---|---|
| Regole applicative tipizzate, verifiche dei proprietari, permessi PostgreSQL | Stessa semantica per UI, AI, API e worker. Le verifiche sensibili possono partecipare alla transazione. | Prima soluzione. Un responsabile per la regola, punti di applicazione vicini ai dati. Evitare copie divergenti di regole nei prompt. |
| Row-Level Security | Seconda linea per alcuni accessi a righe private. | Valutare tabella per tabella dopo verifica di ruoli, pool, proprietari delle funzioni e possibili fughe tramite vincoli. Nessun affidamento esclusivo. |
| OpenFGA o servizio relazionale ispirato a Zanzibar | Relazioni condivise, eredità di permessi, criteri di consistenza espliciti. | Studiare il modello di consistenza. Introdurre un servizio separato solo se relazioni e distribuzione lo rendono utile e la revoca è dimostrabile fra due sistemi. |
| Registro di operazioni e adattatori dedicati | Delimitazione di input, uscite e conseguenze. | Prima scelta per Temporal e operazioni sensibili. MCP rimane un'interfaccia eventuale di integrazione H17 con gli stessi controlli. |
| Classificatori e filtri di istruzioni indesiderate | Segnali di rischio e triage di sorgenti complesse. | Aggiuntivi. La correttezza dell’autorizzazione deve sopravvivere a classificatore assente o errato. |

## Cosa non si può dedurre dalle offerte commerciali

L’uso dei dati per addestramento, lo stato dell'applicazione, i registri di sicurezza, la cache, i file e i servizi terzi hanno condizioni diverse. Il [confronto delle documentazioni](19-22-evidenze.md#h20) mostra perché registrare il profilo effettivamente disponibile per progetto e funzione. Evitare una singola etichetta «provider privato». La qualifica riguarda uno specifico percorso nella specifica configurazione. Il passaggio da un modello locale a uno esterno impone una proiezione nuova. L’acquisto di un piano migliore non estende le categorie trasferibili.

**Confine di rilascio.** Le classi e i valori iniziali di C20 sono proposte tecniche conservative. Il dossier per dati reali deve coprire destinazioni, contratti pertinenti, tempi, categorie speciali, processo di cancellazione e gestione degli incidenti. Questa specifica non certifica conformità normativa o idoneità di una configurazione commerciale.
