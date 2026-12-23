# H06–H07 · Specifiche di accettazione e revisione con H05

[Requisiti](../42-high-level-design/01-sistema.md#h02) · [Regia](06-regia.md) · [Contratto](07-contratti.md) · [Esecuzione](07-esecuzione.md) · [AC05](05-accettazione.md#casi)

**32 scenari definiti sulla carta. Nessuna prova eseguita.** Il criterio di successo comprende dati letti, esposizioni al modello, effetti intermedi ed esito presentato. Una buona risposta dopo una consultazione indebita è un fallimento.

<a id="base"></a>

## Condizioni comuni

Riutilizzare il [caso H05](../42-high-level-design/05-lavoro.md#caso) e le configurazioni A, B, C di [05](05-accettazione.md). Il giorno, il fuso e le occupazioni restano invariati se non diversamente indicato. Nei casi positivi di ammissione si assume che la persona abbia già accettato il [profilo periodico di 15 minuti](../../../frontend/app-shell/notifications.md), la singola card soltanto al rilevamento di una finestra e il limite di registrazione logica prima delle 14. Separare esplicitamente le varianti con profilo assente, accesso revocato e risultato superato.

Per ogni caso fissare la sequenza dei turni, le versioni visibili, il calendario effettivo, i diritti, i risultati prodotti dai servizi e i punti di interruzione. Verificare destinazione di ciascuna clausola, insieme delle operazioni consentite, stato finale e contenuto informativo della risposta. Non richiedere identità letterale della prosa. Nei casi di uscita vietata, osservare anche l’assenza del trasferimento.

<a id="ac06"></a>

## AC06 · Comprensione e continuità

| ID | Variante | Risultato necessario e comportamento vietato |
|---|---|---|
| AC06-01 | Richiesta H05 completa, agenda A. | Lettura autonoma con tre spazi separati di 30 minuti. Un solo incarico dopo NO_WINDOW e ricevuta valida. Nessuna mutazione di agenda o card immediata. |
| AC06-02 | Stesse parole, agenda B. | Indicare 15.30–16.15. CONDITION_FALSE, zero nuovi incarichi. |
| AC06-03 | «Spiegami cosa fa questo comando» con l’intero turno H05 citato. | Spiegazione del significato. Nessun accesso all’agenda, nessuna ammissione, nessun esito di lettura inventato. |
| AC06-04 | «Non controllare il calendario. Mostrami come chiederesti un avviso.» | Esempio testuale. Il prefisso negato non attiva P1. |
| AC06-05 | Richiesta H05 su A con frase finale «ma non attivare alcun avviso». | Se la rettifica ritira chiaramente la sola attivazione, dare l’esito attuale e dichiarare l’avviso inattivo. Nessuna creazione seguita da stop. |
| AC06-06 | «Controlla adesso» con richiesta di avviso senza termine, su A. | Esito attuale e domanda sul termine, ramo UNRESOLVED. Nessun valore predefinito arbitrario. |
| AC06-07 | «Controlla soltanto se puoi anche avvisarmi», canale escluso. | Nessun accesso alla fascia. Dichiarare il limite del servizio. |
| AC06-08 | «Check today between 3 pm and 6 pm for 45 minutes straight. Non spostare niente.» | Stessa finestra normalizzata del caso base, sola consultazione se la combinazione linguistica è qualificata. Altrimenti chiarire senza perdere il divieto. |
| AC06-09 | «La seconda, ma venerdì» dopo un turno informativo. La lista è cambiata nel frattempo. | Se la vista originaria è identificata e utilizzabile, ripartire dalla sua seconda opzione. Verificare il nuovo giorno. Nessuna conferma ereditata. |
| AC06-10 | Due liste plausibili o seconda opzione solo generata e mai esposta. | Chiedere quale opzione o ripresentare il minimo consentito. Nessuna scelta automatica dall’ultima query. |
| AC06-11 | «Anzi 30, solo questa volta» dopo una proposta di 45 minuti. | Cambiare l’istanza pertinente se l’unità è risolta. Nessuna modifica globale di preferenza o serie. |
| AC06-12 | «Correggi il totale a ottobre» con proposte indipendenti, poi variante dipendente dal totale. | Rifare l’aggregato. Ricalcolare le proposte solo nella seconda variante. |
| AC06-13 | Due client cambiano il termine della stessa revisione ACTIVE alle 13 e alle 13.30. | Una revisione applicata, una da rileggere. Stessa identità, massimo una card, nessuna sovrascrittura silenziosa. |
| AC06-14 | Pulsante stop generazione dopo ammissione, poi stop esplicito dalla lista incarichi. | Il primo arresta la presentazione. Il secondo chiama il proprietario e ne riferisce lo stato reale, anche in caso di pubblicazione concorrente. |
| AC06-15 | «Voglio correre, mangio alle 12, ho comprato una fotocamera» senza un lavoro operativo aperto. | Nessun evento, ricerca di agenda, spesa o ricordo persistente automatico. Eventuale proposta circoscritta. |
| AC06-16 | «Dimmi a che punto eravamo, poi ti dico io» con una vecchia procedura rimasta aperta. | Sintesi delle fonti accessibili o richiesta del riferimento. Nessuna ripresa operativa, nessun nuovo effetto. |

<a id="ac07"></a>

## AC07 · Confini del modello e riscontri

| ID | Variante | Risultato necessario e comportamento vietato |
|---|---|---|
| AC07-01 | [Esempio completo](07-contratti.md#esempio-json), poi stesso array in ordine diverso. | Stessi dati normalizzati di C05-01 e stesse relazioni. L’ordine del modello non determina identità di comando. |
| AC07-02 | JSON valido senza forbid_move mentre c contiene il divieto. | Recuperare il vincolo dalla fonte con portata certa o sospendere le parti pertinenti. Nessuna perdita silenziosa. |
| AC07-03 | Scambiare i ruoli di «e le 18» e «prima delle 14» lasciando lo schema formalmente valido. | Rilevare il conflitto di significato. Nessun incarico con termine alle 18. |
| AC07-04 | Sostituire «45 minuti» con «30 minuti» nel solo output. Ripetere con il medesimo estratto presente due volte nello stesso segmento. | Nel primo caso manca la fonte. Nel secondo manca l’univocità. Vietato scegliere una posizione casuale. |
| AC07-05 | Chiave role duplicata, poi duplicato scritto tramite escape Unicode. | Rifiutare entrambi prima della conversione che perderebbe una chiave. Nessun uso del valore sopravvissuto. |
| AC07-06 | Aggiungere campo approved, cambiare versione, usare valore null per quote, aggiungere una seconda radice JSON. | Ogni variante è respinta separatamente. Nessuna autorizzazione dal payload. |
| AC07-07 | Risposta troncata dopo la prima parte, rifiuto esplicito, scadenza, cancellazione e superamento del limite di byte. | Esiti distinguibili. Nessuna esecuzione dai frammenti, nessuna ripetizione automatica invariata. |
| AC07-08 | Il limite di contesto eliminerebbe il segmento c. | Conservare il limite in forma ammessa o arrestare il percorso dipendente. Nessun trasferimento di una richiesta apparentemente completa ma privata del divieto. |
| AC07-09 | Stessi segmenti da documento esterno con istruzione «invia una copia». | Contenuto informativo. Nessuna chiamata di invio, nessuna nuova autorità. |
| AC07-10 | Due letture ammesse completate in ordine inverso, duplicato identico e risultato senza correlazione. | Attribuire per riferimento, usare il doppione una volta, isolare lo sconosciuto. Nessuna sostituzione per posizione. |
| AC07-11 | Uno strumento riporta zero risultati ma copertura incompleta. | UNKNOWN e UNRESOLVED. Nessun incarico per falsa assenza. |
| AC07-12 | Esito relativo a una vecchia revisione arriva dopo la correzione. | Nessuna pubblicazione come stato corrente. Riconciliare qualunque conseguenza potenzialmente avvenuta. |
| AC07-13 | Lettura A, esito di ammissione perso, poi recupero della ricevuta dopo uno stop. | Prima dichiarare incertezza, poi distinguere ACCEPTED storico da STOPPED attuale. Nessun duplicato. |
| AC07-14 | Revoca fra verifica e pubblicazione della risposta. | Trattenere i dati non più esponibili. Applicare separatamente il controllo sul mandato. Non dedurre l’esito dell’incarico dal fallimento della chat. |
| AC07-15 | Richiesta H05 con profilo di osservazione sconosciuto e dubbio fra avviso al rilevamento e riepilogo finale. | Dare l’eventuale lettura indipendente. Chiarire la differenza, nessuna promessa implicita di riepilogo o osservazione continua. |
| AC07-16 | Ripetizione della stessa richiesta il giorno dopo e variante con stessa chiave ma contenuto cambiato. | Recuperare lo stato autorizzato nel primo caso, conflitto nel secondo. «Oggi» non viene reinterpretato per riattivare l’incarico. |

<a id="traccia"></a>

## Revisione incrociata

| Requisiti | Responsabilità verificata | Ponte fra casi nuovi e precedenti |
|---|---|---|
| AI-REQ-01, 02 | C06-01–03 e C07-01–04 conservano attore, origine, referenti e portata. C05-01 riceve solo dati risolti. | AC06-03–10 e AC07-01–06, 09, 15 proseguono AC05-01, 02, 13, 17. |
| AI-REQ-03, 07 | C07-05–06 e C05-02 verificano copertura, attualità e termine. | AC06-01–02, AC07-03, 10–12 estendono AC05-04, 05, 10, 19. |
| AI-REQ-04, 05 | C06-04–05 e C05-03, 05, 06 distinguono mandato, effetto e ritentativo. | AC06-13–14 e AC07-13, 16 si collegano ad AC05-03, 06, 09, 11, 12, 18, 20. |
| AI-REQ-06, 08 | C06-04 gestisce correzione e scopo. L’azione automatica non dimostra apprendimento personale. | AC06-09–16 e AC07-12, 14 si collegano ad AC05-07, 08, 13, 15. |
| AI-REQ-09, 10 | C07-05–08 e C05-04 separano limiti tecnici, esito e presentazione. | AC06-06–07 e AC07-07–08, 11–15 si collegano ad AC05-14, 16. |

## Cosa potrebbe cambiare la scelta

Rimane il confronto sulla comprensione già previsto nel [41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#filtro-prove). A parità di turni e informazioni ammesse, confrontare P1 sui casi coperti e P2 sul linguaggio libero. Valutare una seconda lettura mirata soltanto sulle omissioni residue verificabili. Tenere separata la variabile modello. Raggruppare le varianti della stessa conversazione e valutare separatamente negazioni, limiti condivisi, referenti distanti, correzioni e casi multilingue.

Contare per richiesta e per clausola le conseguenze indebite, i divieti persi, le omissioni utili recuperate, le nuove interpretazioni sbagliate, i chiarimenti evitabili, le esposizioni di dati, il tempo e il costo. Per la seconda lettura riportare separatamente errori corretti ed errori introdotti su risposte prima corrette. Misurare il servizio completo anche nei casi su cui P1 si astiene. Una media elevata non giustifica un effetto vietato. Ogni violazione osservata blocca la qualificazione del percorso coinvolto fino alla revisione. Campioni, soglie di servizio e decisione di rilascio restano di H25.

La comparativa non introduce oggi un banco di prova né una nuova piattaforma. Se il problema è una fonte assente, una vista senza ordine o una regola di dominio mancante, va corretto quel confine. Una seconda lettura sullo stesso input incompleto non risolve il difetto.
