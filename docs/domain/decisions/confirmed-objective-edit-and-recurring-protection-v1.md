# Obiettivi di Attività ed Eventi

**Contratto funzionale del 14 dicembre 2026** · Timeline · candidato di prodotto.
Questo documento riunisce le regole di creazione, registrazione, correzione,
protezione e ricorrenza. Sostituisce le precedenti opzioni di verifica per
singolo obiettivo. Lo [stato delle implementazioni e delle prove](../../workstreams/timeline-temporal-operational-map.md)
si legge separatamente. Una regola descritta qui può essere ancora da implementare.

## 1. Che cosa rappresenta un obiettivo

Un obiettivo temporale descrive un risultato atteso per una specifica Attività,
per un Evento o per una loro singola occorrenza. Si può usare anche senza Mondo.
Il [Goal](../concepts/goal.md) di un Mondo può riguardare un periodo più ampio.
Per esempio, raggiungere il livello B2, studiare cinque ore alla settimana e
completare venti esercizi oggi sono domande diverse. Il calendario conserva il
dato del giorno e la sua provenienza. Un futuro aggregato deve distinguere
giorni senza dati, risultati insufficienti e risultati raggiunti.

Distinguere sempre la definizione, un eventuale valore provvisorio,
l'osservazione confermata e la [valutazione](../concepts/criterion-evaluation.md)
rispetto al criterio valido. Il trascorrere del tempo, un Play, uno Stop o
la fine di un Evento da soli non dimostrano che l'utente abbia letto, corso
o superato un esame. Nessuna scadenza trasforma il silenzio in zero o in un
fallimento. Eventuali suggerimenti dei Mondi sul percorso restano separati.

## 2. Crea e Modifica

La lista ordinata è condivisa da Crea avanzato e Modifica, incluse singole
istanze e serie. Ogni riga ha un titolo, un tipo di risultato e i soli campi
pertinenti. Sono ammessi più obiettivi sullo stesso soggetto. Il cambio di
tipo elimina i dati incompatibili dalla bozza. Aggiunta, rimozione, riordino
e cambi di criterio passano dal salvataggio del modulo. Annulla scarta le
variazioni. Rimuovere una definizione e cancellarne il risultato sono azioni
distinte.

| Risultato | Criterio e dato |
| --- | --- |
| Sì / No | Una risposta esplicita. No è una risposta valida. |
| Quantità | Valore numerico confrontato con ≥, ≤ o =. Unità testuale facoltativa. Sono ammessi zero, negativi e decimali. |
| Intervallo | Minimo e massimo inclusi, con massimo strettamente maggiore del minimo. |
| Valutazione | Raggiunto, Parziale, Non raggiunto o Non valutabile. |
| Durata | Tempo dichiarato manualmente in ore, minuti e secondi. Ore anche oltre 24, minuti e secondi tra 0 e 59. Soglia o intervallo inclusivo. |
| Sessione | Misura specifica di una Sessione della stessa Attività, secondo la sezione 4. |

In Crea, Modifica, Inspector e Rettifica le durate usano il controllo a
segmenti degli [orari](../../product/temporal/timezone-and-time-editing.md)
con ore, minuti e secondi. La regola TMP-CLOCK-007 si applica anche
a digitazione e incolla. Il rifiuto di 60 o 99 nei minuti o secondi conserva
il valore precedente, anche quando è assente. Vale per Target, Min e Max delle misure
temporali di Sessione. Le frecce aggiungono o sottraggono l'unità indicata,
con riporto fra i segmenti e limite inferiore zero. Un campo interamente
vuoto resta senza dato. La durata può superare 24 ore e si salva in secondi.
Il selettore dell'ora del giorno rimane riservato agli orari di calendario.

I primi cinque tipi sono indipendenti dalle Sessioni. Scrivere «km», «min»
o «ore» come unità non crea associazioni. Nessuna riga espone più «Verifica
dell’obiettivo», «Nessuna richiesta», «Chiedi al termine» o «Valutazione
automatica». Le politiche storiche di verifica non devono generare richieste
nella vista Sessioni. La politica di svolgimento dell'Attività o dell'Evento
è un fatto distinto. Conservare i dati preesistenti nelle letture e nei
salvataggi estranei, compresi quelli delle serie.

## 3. Risultati manuali nell'Inspector

L'Inspector raccoglie i risultati. Un obiettivo generale è compilabile
dall'inizio pianificato anche se la Sessione non è mai partita. Prima
dell'inizio è leggibile. Una Sessione successivamente sospesa, cancellata
o dichiarata Non svolta non altera il valore manuale. Per un'Attività
su più intervalli il primo inizio apre la compilazione. Per tutto il giorno
usare il confine civile nel fuso effettivo. Non anticipare il giorno usando UTC.

Un input valido può esistere in bozza. Solo Conferma accetta il risultato.
Un campo vuoto non vale zero. Per un obiettivo di almeno 30 pagine, 0 e 15
sono risultati confermati non raggiunti, 30 è raggiunto. Un dato mancante
resta Non registrato. «Non valutabile» è una scelta qualitativa esplicita.
In Modifica il risultato registrato è leggibile e la definizione è protetta.
Correggi modifica il risultato con controllo di revisione e conserva la storia.
Elimina registrazione richiede conferma esplicita e conserva la definizione.

## 4. Obiettivi di tipo Sessione

Solo un'Attività con Sessioni configurate può proporre questo tipo. La riga
chiede la misura, la regola, l'eventuale soglia e la Sessione principale o una
singola Sessione nominata. Si possono usare più criteri sulla stessa Sessione.
L'identità appartiene alla configurazione della Sessione nell'istanza. Una
rinomina, un nome duplicato o un cambio d'ordine non devono spostare il
collegamento. La rimozione della sorgente richiede di risolvere i riferimenti.
Un Evento e gli obiettivi manuali non hanno selettore di Sessione.

La fonte è la [registrazione della Sessione](activity-session-operational-lifecycle-v2.md),
incluse registrazioni retroattive e correzioni salvate. Le ore pianificate non
sono una misura. Dalle 15 alle 15:40 con cinque minuti di pausa si ottengono
35 minuti attivi e 40 complessivi. I chilometri percorsi rimangono sconosciuti.
Non sommare due volte durate di principale e secondarie sovrapposte.

| Misura | Calcolo sulla sola Sessione selezionata |
| --- | --- |
| Tempo attivo | Somma delle finestre attive, pause escluse. |
| Durata complessiva | Dall'inizio alla fine, comprese le pause. |
| Numero di pause | Numero delle pause reali, compresa quella aperta durante il live. |
| Durata delle pause | Somma delle pause. Quella aperta continua a crescere. |
| Continuità | Massima singola finestra attiva senza pause. |
| Svolgimento | Raggiunto a conclusione della Sessione registrata. Nessuna soglia. |

**Non svolta** è un esito esplicito e produce **Non raggiunto** per tutti e
sei i criteri, anche con una soglia massima. Non assegnare zero secondi o
zero pause. Lo stesso vale per una secondaria esplicitamente inclusa nella
cascata. Una secondaria rimasta senza registrazione continua invece ad
attendere. Un obiettivo Sì/No manuale non cambia mai per effetto del Play.

Prima del Play il dato manca. Durante il Play il progresso è provvisorio.
La pausa ferma il tempo attivo. Lo Stop o il salvataggio retroattivo rendono
valutabile la misura. Una rettifica della sorgente aggiorna la valutazione.
La cancellazione della registrazione riporta il criterio in attesa. Annullare
una modifica della Sessione lascia invariato il dato accettato. Non creare
un secondo risultato manuale modificabile, né bloccare l'eliminazione della
registrazione con una dipendenza circolare. Le soglie massime ed esatte
possono cambiare esito prima dello Stop.

## 5. Pannello laterale

«Da registrare» raccoglie soltanto le Sessioni da registrare. La ricerca,
il raggruppamento, l'ordine principale/secondarie e i blocchi restano quelli
del contratto Sessioni. Le mancate compilazioni degli obiettivi rimangono
separate. La tab Obiettivi raccoglie i risultati manuali mancanti delle
Attività e degli Eventi trascorsi. Attendere la fine dell'ultimo intervallo
pianificato. Cercare per titolo o nome dell'obiettivo e aprire l'Inspector
dell'istanza corretta. Conservare la card finché restano obiettivi da compilare.
I criteri Sessione si consultano nell'Inspector e non richiedono un input.
Concludere una Sessione non registra gli obiettivi manuali e
confermare un obiettivo non risolve una Sessione. Per le superfici della Home
vedere il [riferimento tecnico](../../frontend/home/timeline-context-rail.md).

## 6. Protezione e cancellazione dei risultati manuali

Una definizione senza risultato può essere modificata, spostata o rimossa.
Con risultato confermato mostrare titolo, regola e valore accettato nella
riga originale. Bloccare cambio del titolo, tipo, soglia, unità, ordine e
rimozione ordinaria. Una lettura incompleta non autorizza lo sblocco.
La cancellazione esplicita deve superare tutti i controlli seguenti.

- Il popup identifica l'obiettivo e offre Annulla e la conferma distruttiva.
  Annulla nel popup lascia tutto invariato. Nell'Inspector la conferma agisce
  sul solo risultato selezionato. Il salvataggio automatico di un input
  provvisorio resta distinto dalla conferma.
- In Modifica, per Attività, Eventi e singole istanze, confermare il popup
  prepara l'eliminazione. «Applica rettifica» prepara il nuovo valore.
  La riga mostra l'operazione da salvare e mantiene la definizione protetta.
  «Ripristina» scarta la singola operazione. Annullare o chiudere scegliendo
  «Scarta modifiche» conserva tutti i risultati accettati.
- Solo «Salva modifiche» invia insieme al resto del modulo le operazioni
  preparate per Sì/No, Quantità, Intervallo, Valutazione e Durata.
  Una sola operazione per obiettivo e valutazione attesa obbligatoria.
  Una registrazione appartiene alla sola istanza selezionata. Un conflitto
  o un errore annulla la transazione e lascia disponibili le modifiche locali.
  Per gli obiettivi di tipo Sessione si modifica la registrazione sorgente
  secondo il [ciclo delle Sessioni](activity-session-operational-lifecycle-v2.md).
  Non si crea un secondo risultato manuale.
- L'eliminazione fisica comprende osservazioni, valutazioni, correzioni,
  cronologia, conferme degli input e dati di ripetizione del comando relativi
  a quel risultato. Non rimane un risultato marcato come cancellato. Non
  introdurre un nuovo archivio di cancellazioni nei dati dell'utente. I log
  infrastrutturali esterni seguono il loro ciclo di vita.
- Conservare identità, ordine e criterio della definizione. Conservare tutti
  gli altri obiettivi e le Sessioni. Rileggere la fonte dopo il successo.
  Nell'Inspector torna il campo vuoto, in Modifica torna la definizione
  modificabile. Per un elemento trascorso la card riappare in Obiettivi.
- Una revisione superata, un risultato cambiato, una conferma concorrente o
  un proprietario diverso bloccano l'intera operazione. L'API autenticata
  verifica utente, intenzione e revisione attesa. Una replica della conferma
  precedente o la rimaterializzazione della serie non possono ripristinare un
  risultato cancellato. La nuova registrazione ha una nuova identità.

## 7. Serie, istanze e copie

Una Sessione in corso, in pausa o conclusa protegge l'istanza. Anche un
risultato accettato, un'eccezione esistente o una modifica locale a metadati,
orari, struttura o obiettivi proteggono l'istanza. Cancellare un risultato
rimuove solo il relativo motivo di protezione.

| Ambito | Regola |
| --- | --- |
| Solo questa | Modificare la sola istanza rispettando i blocchi di Sessioni e risultati. |
| Questa e le successive | Disponibile scegliendo un'istanza libera. Includerla e mostrare in anteprima le successive escluse con le rispettive motivazioni. |
| Dalla prossima istanza | Escludere l'istanza selezionata, quelle già iniziate e le successive protette. |

Per esempio, una Routine giornaliera ha quattro istanze da lunedì a giovedì.
Se martedì sera si modifica la serie partendo dal risultato di lunedì,
lunedì e martedì conservano identità, criteri e risultati. I nuovi criteri
valgono per mercoledì e giovedì, se liberi. La modifica non aggiunge una
quinta istanza. Se la serie è esaurita, l'anteprima rifiuta la modifica
senza riscrivere lo storico. Il [contratto delle ricorrenze](recurring-series-edit-exception-policy-v1.md)
definisce il conteggio e il confine temporale.

Per Attività ed Eventi applicare gli stessi controlli nell'anteprima e
nell'accettazione SQL, sia per modifiche ordinarie che strutturali.
Rifiutare anteprime superate. Più intervalli della stessa Attività possono
avere più card e Schedule, ma rappresentano un solo soggetto.

La duplicazione copia definizioni e soglie. La nuova Attività ha sorgenti
proprie. Rimappare anche dopo una rimozione che abbia lasciato un salto
nella numerazione. Non trasferire risultati, tempi, pause, assenze o bozze
di input. La conversione in serie conserva il soggetto iniziale e la sua
prima Schedule fisica. Ogni occorrenza successiva valuta le proprie Sessioni.

## 8. Rappresentazione tecnica

Il contratto numerico esistente conserva soglia o intervallo nelle revisioni
e nei modelli. Il codice unità riservato `@dante/v1/seconds` identifica Durata.
Per Sessione il codice è `@dante/v1/session/<misura>/<posizione>`. La misura
è una fra `active`, `elapsed`, `pauses`, `paused`, `continuous` e `performed`.
La posizione 0 indica la principale. Le posizioni da 1 a 100 corrispondono
al ruolo pianificato della stessa Attività. Risolverlo nella Schedule
corrente prima di leggere la registrazione. Evitare abbinamenti per nome
o indice nell'elenco filtrato. Bloccare una sorgente mancante. I codici
riservati non sono unità da digitare o mostrare.

I tempi usano secondi interi non negativi. Sommare gli intervalli effettivi
prima di troncare le frazioni. Confrontare istanti assoluti anche al cambio
dell'ora. Per Svolgimento il criterio interno è l'uguaglianza a 1.
La proiezione della Sessione resta consultabile senza creare osservazioni
manuali. Le migrazioni applicate, i permessi e la storia delle definizioni
rimangono intatti. Eventuali nuovi privilegi di cancellazione richiedono
migrazioni in avanti, aggiornamento del dizionario e dei contratti generati.

## 9. Verifica di accettazione

1. Provare Crea, Modifica e Inspector su Attività, Eventi e istanze. Controllare
   valori assenti, zero, estremi inclusi, durata oltre 24 ore, apertura
   all'inizio, soggetto futuro e bozza non confermata.
2. Seguire Play, Pausa, Riprendi, Stop e registrazione retroattiva. Confrontare
   le sei misure prima e dopo correzione, annullamento e cancellazione.
   Ripetere per una secondaria con nome duplicato e per Non svolta.
3. Verificare che un risultato confermato sia protetto in Modifica. Provare
   più correzioni, annullamento del popup, conflitto, eliminazione definitiva,
   ricarica e nuovo inserimento. Nessun doppio footer o sblocco su lettura
   incompleta. Verificare isolamento fra proprietari, privilegi e ripetizione
   dei comandi contro PostgreSQL.
4. Nei percorsi E2E P1/P2/P3 v2 usare attese indipendenti e confrontare
   API e Timeline persistita dopo ciascuna azione. Coprire prima istanza
   fisica, intermedia e ultima, mescolando casi liberi e protetti.
   Escludere duplicati di soggetti, occorrenze e Schedule distinguendo gli
   intervalli legittimi. Verificare entrambe le code dopo ogni mutazione.
5. Per ogni regressione riprodurre il difetto, verificarne la correzione e
   procedere dai controlli mirati al gate completo dei 27 gruppi sullo
   stesso commit. Registrare separatamente implementazione e prove eseguite.
