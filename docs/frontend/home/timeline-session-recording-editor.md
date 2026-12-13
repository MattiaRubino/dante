# Editor delle registrazioni delle Sessioni

**Stato:** riferimento corrente della candidata `feature/timeline-temporal-operational`.

Aggiornamento candidato del 13 dicembre 2026: le eliminazioni sono preparate
localmente e applicate soltanto con **Salva modifiche**, sia qui sia in Modifica
Attività. Annulla/X scartano anche le eliminazioni preparate. La migrazione
richiesta è `20261213_196`.

Verifica dell’owner su **`c13c35e0e`** (13 dicembre 2026):
**35 controlli PostgreSQL PASS** nei quattro moduli richiesti, inclusi i due
cataloghi, e **7/7 E2E Chromium PASS in 1,4 min**, un worker e PostgreSQL
temporaneo 18.6. Il pull è riuscito dopo il backup dei file generati e il blocco
`set -e` è terminato regolarmente. Passano le nuove verifiche su eliminazione
preparata senza scritture, Annulla/scarto, Salva definitivo, Modifica Attività e
registrazioni reali/Non svolta. Build (430 ms) e budget PASS. Fonte:
`Markdown incollato(20261213-110459).md`. Non è il gate completo né
l’accettazione visiva manuale. Le evidenze seguenti restano sui rispettivi SHA.

Verifica dell’owner su `b23f50b01` (13 dicembre 2026):
**7/7 E2E Chromium PASS in 1,5 min**, un worker e PostgreSQL temporaneo 18.6.
Fonte: `Markdown incollato(20261213-093609).md`. Il percorso Da verificare
esteso a tre secondarie passa: blocco dei comandi prima della principale,
Annulla senza scritture, salvataggio della principale, Non svolta su una sola
secondaria, registrazione di un’altra, conservazione dell’ultima pendente
anche cercando il nome già risolto e riletture canoniche dopo la risoluzione.
Build e budget PASS. La suite strutturale Home nello stesso log ha 21 PASS /
2 FAIL sulla preparazione del viewport, corretta separatamente nel solo test;
questa evidenza 7/7 non certifica quei due controlli o il gate completo.

Verifica mirata precedente dell’owner su `87ed46e8f` (12 dicembre 2026):
**1/1 E2E Chromium PASS in 23,6 s**, un worker e PostgreSQL temporaneo 18.6,
con filtro `Review groups unresolved Sessions`. Passano il caricamento
dell’orario pianificato, il raggruppamento, l’apertura dell’editor da riga e card,
Annulla senza scritture, registrazione della principale, Non svolta rapido della
secondaria e riletture canoniche. Build e budget dei bundle PASS.
La prova risolve il precedente errore sull’orario. Le altre sei prove passate
nel giro precedente restano evidenze separate: non è un nuovo 7/7 sullo stesso
sorgente, né accettazione visiva manuale o gate completo.

Evidenze precedenti, conservate sui rispettivi sorgenti:

Rilancio precedente dopo il fix account: **6 PASS / 1 FAIL in 1,4 min**
(`Markdown incollato(20261212-101647).md`). Il nuovo percorso Da verificare
supera il login e si ferma sul caricamento dell’orario della card, prima di
aprire questo editor. La candidata avvia subito la lettura del piano, senza
attendere IntersectionObserver; la verifica browser mirata restava da ripetere (ora passata, come indicato sopra).

Evidenza precedente, `5d1ae086d` (12 dicembre 2026):
regressioni PostgreSQL Session Panel/Home workspace completate senza errori;
**6/7 E2E passati in 1,5 min**. Il settimo, nuovo percorso Da verificare,
riceve 429 durante il login e non raggiunge le verifiche funzionali.
Fonte: `Markdown incollato(20261212-100407).md`. I sette test usano ora
account predisposti distinti; il nuovo giro browser è ancora da eseguire.
Le evidenze precedenti sotto restano riferite ai propri sorgenti.

Verifica precedente dell’owner, 12 dicembre 2026 su `c444fe1bb`:
**6/6 E2E Chromium PASS in 1,5 min**, un worker e PostgreSQL temporaneo 18.6.
Il percorso aggiornato verifica anche Registra dalla sezione Sessioni non
registrate, principale salvata invariata, salvataggio e rilettura della
secondaria. Build e budget dei bundle PASS. Fonte: log del terminale condiviso
in conversazione (avvio dello stack 09:23 UTC). Questa esecuzione non comprende
un nuovo lancio separato dei test backend/catalogo e non attesta il gate completo
o l’accettazione visiva manuale.


Accettazione mirata dell’owner del 12 dicembre 2026 su `4a1438063`:
backend/PostgreSQL e i due cataloghi completati al 100% senza errori, con
exit zero; **6/6 E2E Chromium PASS in 1,3 min**, un worker e PostgreSQL
temporaneo 18.6. Passano anche build e budget dei bundle. Fonte:
`Markdown incollato(20261212-090355).md`. Sono verificati anche avviso futuro,
azioni Correggi/Annulla ed Elimina affiancate e cancellazione della principale
bloccata fino alla rimozione delle secondarie registrate. Questa evidenza non
attesta la revisione visiva manuale o il gate completo del repository.

Evidenze precedenti, conservate sui rispettivi sorgenti:
Il pannello separa Sessioni non registrate / Sessioni non svolte e
riusa l’eliminazione confermata di Modifica. Sul sorgente `6f6025b27` l'owner ha
eseguito i sei E2E autenticati: 5 PASS / 1 FAIL in 1,3 min. Passano anche la
distinzione degli esiti e la cancellazione confermata con rilettura; il primo
test si ferma sul selettore parziale Registra, che intercetta Elimina registrazione.
Il confronto esatto e la presenza del comando Elimina sono stati verificati
nell'ambiente dell'owner su `edb80ac2c`: il percorso prima fallito è PASS,
1/1 in 24,7 s con Chromium, un worker e PostgreSQL temporaneo 18.6.
Quelle evidenze precedono la candidata 195 (avviso futuro, azioni affiancate e
blocco della cancellazione principale con secondarie registrate), ora verificata
nell’esecuzione del 12 dicembre indicata sopra. Le evidenze precedenti restano distinte:
cinque percorsi PASS su `6f6025b27` e uno PASS su `edb80ac2c`, senza attribuire
un'esecuzione completa 6/6 a quest'ultima revisione.
Evidenza browser precedente su `c14c19f51` (11 dicembre 2026): la suite autenticata delle
registrazioni, 6 casi Chromium con un worker e PostgreSQL temporaneo 18.6, è
terminata con exit zero; il blocco `set -e` prosegue alla suite strutturale.
Nel log condiviso manca il riepilogo testuale della prima suite, quindi non ne
si attribuisce una durata. Le 11 prove strutturali Home sono passate in 8,7 s.
Il precedente 6/6 in 1,0 min resta evidenza su `e71c88768`. Questi esiti non
costituiscono accettazione visiva manuale o PASS del gate completo. Regole di dominio:
[`activity-session-operational-lifecycle-v2.md`](../../domain/decisions/activity-session-operational-lifecycle-v2.md).

## Flusso completo e stati della registrazione

Il pannello gestisce le registrazioni dell'Attività selezionata: non modifica il
piano e non completa l'Attività o i suoi Obiettivi. «Sessione attività» indica la
principale generica; «Sessioni» indica le secondarie già configurate.

| Situazione all'apertura | Azioni e contenuto |
| --- | --- |
| Principale configurata, senza registrazione | Riquadro compatto Sessione attività con Registra / Non svolta. |
| Registra sulla principale | Si espandono gli intervalli attivi e, sotto ogni intervallo, + Registra sessione per le secondarie. |
| Non svolta sulla principale | Riepilogo compatto della principale; tutte le secondarie sono comprese nella cascata e mostrate in Sessioni non svolte. La scelta resta una bozza fino a Salva. |
| Principale assente/disabilitata | Ogni secondaria ha un riquadro autonomo con Registra / Non svolta; Registra espande soltanto quel riquadro. |
| Timing già concluso | Intervalli salvati in sola lettura e Correggi; nessuna nuova scelta iniziale che sostituisca automaticamente la registrazione. |
| Non svolta già salvata | Esito registrato con Correggi, compreso quello delle secondarie nella sezione inferiore quando applicabile. |
| Tentativo live ancora aperto | Riepilogo visibile; la gestione resta affidata a Play/Pausa/Riprendi/Stop. |

Il pannello distingue tre parti, senza dedurre il mancato svolgimento dall’assenza di timing:

| Parte | Contenuto e azioni |
| --- | --- |
| Registrazioni | Principale e secondarie con timing salvato o in bozza, negli stessi intervalli padre. |
| **Sessioni non registrate** | Secondarie senza timing, bozza o esito esplicito, in una sezione con bordo ambra. Ogni riga offre Registra / Non svolta. Registra apre la secondaria nel primo intervallo della principale; + Registra sessione resta disponibile nell’intervallo desiderato. Senza principale le righe hanno Registra / Non svolta. |
| **Sessioni non svolte** | Solo scelte Non svolta esplicite, provvisorie o già salvate, comprese le secondarie della cascata principale. Annulla ritira la scelta locale; Correggi riapre quella salvata. |

«Registra» nella sezione inferiore riusa l’assegnazione già presente: apre la
secondaria nel primo intervallo attivo della principale, senza passare da
Correggi sulla principale o su altre secondarie. Con più intervalli, gli altri
rimangono accessibili tramite + Registra sessione / Riprendi. La principale
salvata rimane in sola lettura e conserva la propria registrazione.
Il nuovo timing resta una bozza fino a Salva modifiche; rimuovere la bozza
riporta la secondaria fra le non registrate. Se la principale è ancora live
e non espone intervalli retroattivi modificabili, Registra resta disabilitato:
i controlli live e i vincoli di registrazione non cambiano.

Le sezioni inferiori sono uniche sotto l’intero gruppo e si nascondono se vuote.
Con principale ancora nella scelta iniziale le secondarie da configurare si
espongono dopo Registra; senza principale sono subito disponibili. Non registrata
è assenza di risposta anche prima della scadenza, non un esito Non svolta.
Assegnare una secondaria la toglie da Non registrate; rimuoverne tutti i tratti
provvisori la riporta lì. Scegliere Non svolta la sposta nell’altra sezione e la
esclude dal menu degli intervalli; Annulla rende nuovamente disponibile la scelta.
Correggi su un esito salvato ripropone le scelte previste per la stessa Sessione.
**Salva conserva irrisolte tutte le secondarie lasciate intatte**: persiste solo
le bozze di timing, gli esiti Non svolta scelti e le riaperture esplicite. La
cascata della principale Non svolta resta esplicita e invariata.

| Azione | Risultato persistente |
| --- | --- |
| Aprire, scegliere Registra/Non svolta, modificare gli intervalli | Nessuna scrittura fino a Salva modifiche. |
| Salva con timing valido | Registra/corregge l'esecuzione effettiva; non crea uno stato Non svolta per la stessa destinazione. |
| Salva con Non svolta | Registra il mancato svolgimento senza Sessioni fittizie a 00:00; la principale comprende le secondarie a cascata. |
| Correggi su Non svolta, poi Salva senza scegliere | Ritira l'esito e lascia la destinazione irrisolta, soggetta alle regole correnti di Da verificare. |
| Correggi su Non svolta, poi Registra e Salva | Sostituisce l'esito corrente con timing effettivo, conservando l'evidenza dell'operazione di correzione. |
| Annulla nel footer o X | Scarta le modifiche locali e mantiene tutte le registrazioni/esiti persistenti precedenti. |
| Errore di validazione, scrittura o rilettura | Il pannello resta aperto con bozza ed errore; non presenta il gruppo come salvato. |

L'Annulla nel riquadro riguarda la relativa scelta/correzione locale e lascia
aperto il pannello; l'Annulla nel footer chiude l'intero editor. Durante la
scrittura il footer Annulla e la X sono disabilitati. Il successo confermato
dalla rilettura aggiorna Timeline/Inspector e chiude il flusso verso Home.

## Accesso, fuso e struttura del pannello

L'Inspector di un'Attività mostra l'azione «Registrazioni delle Sessioni»
accanto alle altre azioni solo quando esiste la principale, una secondaria
configurata o almeno un tentativo storico. Il pannello separato riusa il nome
dell'Attività, il fuso di visualizzazione della Timeline e il linguaggio
grafico degli editor Dante. La testata e il titolo dell'Attività restano fissi:
**solo il corpo delle registrazioni scorre** in un'area dedicata. Anche il
footer con «Annulla», eventuale «Salva modifiche» ed errori rimane visibile,
fuori dallo scorrimento; date, orari, menu e pulsanti mantengono gli stessi
controlli interattivi.
I popup di calendario e orario vicini al fondo della regione scorrono
automaticamente in vista, senza portare via dal footer il tasto Salva.
 Su schermi stretti i campi inizio/fine sono impilati.

La presenza dell'azione deriva dalla struttura Activity (`/children`) e dalle
Sessioni già presenti (`/sessions`), anche se una delle due letture non è
disponibile. La lettura specifica dell'editor (`/sessions/editor`) avviene
soltanto quando si apre il pannello; un suo errore viene mostrato lì, senza
nascondere preventivamente l'azione nell'Inspector. Il database persistente
deve comunque avere la migrazione dell'editor applicata per leggere e salvare
le registrazioni; lo stack E2E usa un database temporaneo migrato.

Ogni tentativo conserva il proprio identificativo. La riga vuota offre
«Registra»; dopo la lettura canonica del salvataggio offre «Correggi» sulla
stessa Sessione. Un tentativo ancora aperto è visibile ma non editabile qui:
Play/Pausa/Riprendi/Stop restano nei controlli live. L'editor consente di
specificare gli intervalli **attivi** con la stessa riga data/ora di Crea e
Modifica, fino a 100 intervalli per registrazione. Lo spazio tra la fine di
un intervallo e l'inizio del successivo è una pausa: non esiste un modulo
separato «+ Pausa». Il salvataggio converte queste lacune nelle `pause_ranges`
fattuali già previste dall'API. La barra distingue tempo attivo e pause.
Il campo non rappresenta l'orario pianificato della Sessione interna.

Il pannello usa gli stessi selettori data e ora di Crea/Modifica, nel fuso di
visualizzazione passato dall'Inspector (Timeline; fuso del dispositivo come
fallback). Il fuso non si cambia dentro l'editor; gli orari locali sono convertiti
in istanti assoluti prima della scrittura. Quando è presente la Sessione attività, l'editor usa due livelli:
ogni intervallo attivo della principale è un padre, sotto il quale l'azione
«Registra sessione» sceglie una Sessione secondaria già configurata.
La scelta non crea una nuova definizione. La principale e le secondarie
ancora da registrare sono configurabili nella stessa bozza, senza dover
salvare prima la principale. Se una Sessione già scelta per l'intervallo 1
riprende nell'intervallo 2, il menu offre **«Nome · Riprendi»**:
aggiunge un altro intervallo attivo **alla stessa registrazione**, non
crea un nuovo tentativo. Ogni tratto della secondaria è presentato sotto
il relativo intervallo attivo padre, con la propria riga data/ora.
La pausa fra due tratti secondari include necessariamente la pausa della
principale. La secondaria conserva una sola SessionRef, un'unica bozza e
un'unica scrittura, anche se appare in più intervalli padre. Una
registrazione già conclusa può essere ripresa retroattivamente tramite
correzione della stessa SessionRef e nuovo MaterialState, mai con
un secondo tentativo fittizio. Le pause sono i vuoti tra intervalli attivi e non esiste
un editor separato delle pause. Due secondarie possono sovrapporsi tra
loro; due intervalli della stessa Sessione no.

«Aggiungi intervallo» crea una riga già valida solo quando
esiste spazio nel passato: inizio minimo = fine del precedente + 1 minuto,
fine massima = ora attuale e, nelle secondarie, anche fine del padre.
Durata e pausa minime delle nuove registrazioni: 1 minuto.
Senza spazio crea una riga nello stesso layout, con i consueti selettori
DANTE, l'inizio precompilato a fine precedente + 1 minuto se noto, la fine vuota quando non esiste spazio ammissibile e la stessa X di rimozione. Il nuovo intervallo
si completa automaticamente alla conferma dei campi, senza pulsanti
aggiuntivi. Per liberare spazio si modificano esplicitamente gli
intervalli esistenti: nessuna divisione automatica del precedente.
Se confermare la fine non lascia nemmeno un minuto tra l'inizio provvisorio
e il limite attuale o del padre, la fine resta vuota: non si visualizza una
fine precedente all'inizio. Se il limite è l'ora attuale, il messaggio è
«Non puoi registrare nel futuro. Fine massima: …», anche se la fine resta vuota
o il campo viene normalizzato. Non viene sostituito dall'avviso sulla pausa.
Il vincolo di un minuto di pausa e uno di durata resta valido; il relativo
messaggio si usa quando il problema riguarda gli intervalli o il padre,
senza un valore richiesto oltre l'ora attuale.
Le altre righe non sono corrette automaticamente.
Dopo un POST accettato, la rilettura
deve confermare tutte le ricevute prima di sostituire le righe e cancellare
la bozza: una risposta incompleta lascia visibili gli input e conserva gli
identificativi delle operazioni per un tentativo idempotente.

Una secondaria deve restare dentro i tratti attivi della principale.
**Durante la digitazione la UI non riscrive l'orario:**
i componenti DANTE acquisiscono ore e minuti separatamente.
Alla conferma (uscita dal controllo, Invio o scelta della data)
il motore temporale applica minimo e massimo da precedente,
successivo, padre e ora attuale, correggendo **solo il campo confermato**.
Quando una freccia sposta un estremo oltre l'altro, il valore appena scelto
resta provvisoriamente visibile: si può spostare anche l'altro estremo senza
che il primo torni al vecchio orario. La riga segnala la durata minima finché
l'intervallo è invalido e «Salva modifiche» lo rifiuta. Restano invariati
i limiti fattuali dell'ora attuale, degli intervalli vicini e del padre.
Se non esiste un valore ammissibile, la riga resta editabile con
messaggio locale con i limiti effettivi («Inizio minimo: 10:32»,
«Fine massima: 11:00»). Il bordo della riga e il solo orario
responsabile sono evidenziati. Nessun pulsante Adatta ai limiti:
la normalizzazione avviene alla conferma del campo. Salva rifiuta
l'eventuale violazione ancora presente, evidenziando il singolo intervallo
sbagliato; PostgreSQL ripete la verifica autorevole. Una modifica
temporaneamente invalida di un intervallo padre non deve far sparire,
spostare o rimontare le secondarie: l'appartenenza visiva dei singoli
tratti è stabile durante la bozza, anche quando si modifica prima
l'inizio e poi la fine. Dopo un salvataggio valido, la gerarchia si
ricostruisce dagli intervalli effettivi salvati. Anche «Registra sessione»
resta selezionabile quando il padre è momentaneamente invalido: viene
predisposto un intervallo secondario provvisorio da correggere insieme
al padre prima del salvataggio. Nessuna bozza provvisoria viene scritta
senza la verifica temporale finale.
Con principale disabilitata, le secondarie usano blocchi autonomi con gli
stessi controlli, senza limiti di padre inventati.

Il salvataggio di principale e secondarie avviene tramite un comando
di gruppo atomico, in una transazione SERIALIZABLE, ordinando principale
prima delle secondarie e riportando qualsiasi errore senza scritture
parziali. Il vecchio comando di una Sessione per volta rimane disponibile
per compatibilità, ma non è più usato dal nuovo pannello. Il client
verifica le ricevute e la rilettura canonica prima di abbandonare i dati
temporanei e, **solo dopo conferma**, chiude il pannello e l'Inspector
riportando alla Home. In caso di errore o riscontro incompleto, il pannello
resta aperto e conserva le modifiche. Le registrazioni salvate sono mostrate in sola lettura;
«Correggi» è accanto all'intervallo e apre la modifica della stessa
Sessione. Correggere mantiene SessionRef e storico MaterialState.
Una Sessione live aperta non è correggibile qui.
La correzione simultanea di principale e secondarie verifica il loro stato
finale alla fine della transazione: spostarle insieme non viene respinto a
causa dei vecchi orari. Il comando singolo mantiene lo stesso vincolo alla
fine della propria transazione.

Il pannello mantiene la stessa riga data/ora di Create/Edit ma
rimuove il testo decorativo sul fuso. Il nome dell'Attività è sopra
la card principale. Aggiungi intervallo modifica soltanto i tratti
attivi della registrazione, mai gli Schedule dell'Activity.

Il calendario usa orari locali nel fuso indicato e converte in istanti
assoluti prima della scrittura. Un'ora inesistente durante il cambio d'ora
è rifiutata; per un'ora ripetuta l'utente sceglie «Prima volta» o «Seconda
volta». Una correzione ripropone la scelta corrispondente all'istante già
registrato. Gli errori di input o del server
restano accanto al modulo attivo. Il salvataggio del pannello è atomico per il gruppo di registrazioni
modificate, ma ogni Sessione conserva il proprio tentativo e la propria
identità. Non cambia la configurazione di Activity, Schedule o delle altre
Sessioni non incluse nella richiesta. Dopo il
successo, il pannello rilegge la fonte canonica, notifica Timeline,
Inspector e pannello destro e chiude l'Inspector. Una registrazione già conclusa non torna
avviabile per effetto del salvataggio.

## Relazione con Da verificare

Restano valide le regole di ammissione della [decisione di dominio](../../domain/decisions/activity-session-operational-lifecycle-v2.md#review-queue):
fine del piano corrente in assenza di esecuzione, sospensione durante la
principale aperta, revisione delle secondarie mai avviate dopo uno Stop reale
anche prima della fine pianificata. Un tentativo effettivo non torna mai
«mai avviato» per uno spostamento del piano.

Un Non svolta salvato risolve la destinazione interessata; quello della
principale risolve anche le secondarie a cascata. Il gruppo non deve più
richiedere verifica per queste Sessioni. Altri elementi ancora irrisolti
restano governati dalle proprie regole: salvare una registrazione non conferma
implicitamente Obiettivi o altri risultati. Una riapertura salvata torna
verificabile solo quando ricorrono le condizioni di ammissione esistenti.

Le card raggruppate di Da verificare aprono ora questo stesso editor tramite
Registra sulla riga, titolo o click sul resto della card, mantenendo il fuso
della Timeline. Ricerca e aggiornamento sono descritti nel
[riferimento del pannello](timeline-context-rail.md). Il comando rapido Non
svolta della coda scrive subito l’esito con la stessa transazione e rilettura;
le scelte dentro l’editor restano invece bozze fino a Salva. Nessuna scelta è
dedotta dalla sola apertura e non esiste una seconda versione dell’editor.

## Verifica e fonti dell'implementazione

La copertura corrente è nel componente
[`activity-session-recording-editor.test.tsx`](../../../apps/web/src/features/home/ui/timeline/activity-session-recording-editor.test.tsx),
nelle regole temporali
[`session-recording-time-rules.test.ts`](../../../apps/web/src/features/home/ui/timeline/session-recording-time-rules.test.ts)
e nella suite reale autenticata
[`temporal-session-recording-editor.spec.ts`](../../../apps/web/e2e/auth/temporal-session-recording-editor.spec.ts).
Gli esiti per SHA, ambiente e limiti di accettazione sono nel
[ledger del workstream](../../workstreams/timeline-temporal-operational-map.md).
Le migrazioni 193/194 e le garanzie di persistenza sono descritte nel
[riferimento database del workstream](../../database/timeline-temporal-operational.md).

Le esecuzioni sotto sono evidenza storica della prima implementazione, non
sostituiscono il risultato corrente 6/6 riportato in testa.

Il test browser autenticato `temporal-session-recording-editor.spec.ts`
copre Create → Inspector → Registra → Correggi e rilegge la Sessione dal
backend dopo entrambi i salvataggi. L'owner lo ha eseguito sullo stack reale
con PostgreSQL migrato: **1 passato in 22,0 s** sul commit `9eefa40` e
**1 passato in 20,9 s** dopo il riordino grafico del commit `e1e4d6c`.
La revisione visiva manuale e il gate completo restano separati.

## Esiti «Non svolta»

Per una Sessione principale mai registrata il pannello propone Registra / Non svolta.
Registra apre gli stessi intervalli esistenti. Non svolta comprende a cascata tutte
le Sessioni interne; non crea timing o Sessioni di durata zero. Non può sostituire
esecuzioni già esistenti, comprese quelle ancora aperte. La card rimane nella
collocazione pianificata e indica «Sessione attività: non svolta» senza Play.
Con principale disabilitata ogni Sessione interna ha la propria scelta iniziale.
Le esecuzioni già registrate conservano presentazione e correzione esistenti.

Le secondarie senza risposta appartengono a Sessioni non registrate; quelle
marcate esplicitamente appartengono a Sessioni non svolte. Il salvataggio non
converte più le secondarie intatte in mancati svolgimenti. Aprire il pannello,
scegliere Registra o spostare una scelta fra le sezioni non persiste niente fino a Salva.
Il salvataggio resta atomico e la rilettura canonica deve confermare gli esiti.
Le dichiarazioni salvate sospendono i comandi live fino alla loro riapertura esplicita.

## Correzione della registrazione «Non svolta»

Le secondarie esplicitamente dichiarate assenti sono in **Sessioni non svolte**. Non svolta è una
registrazione esplicita: in Modifica mostra il proprio record e il comando
Elimina registrazione con conferma, come le altre registrazioni. La principale
non svolta blocca orari/intervalli; qualunque registrazione blocca il cambio della
configurazione principale; una secondaria non svolta protegge la sua rimozione,
con la stessa distinzione già applicata ai tentativi conclusi delle secondarie.

Nel pannello delle registrazioni Correggi riapre la scelta Registra / Non svolta.
Salvare dalla scelta iniziale ritira l'esito corrente e lascia la Sessione da
verificare secondo le regole esistenti. Registra consente invece un nuovo timing
fattuale. Riaprire la principale riapre anche tutte le secondarie della cascata.
Le secondarie riaperte singolarmente non tornano automaticamente non svolte al
salvataggio, finché non viene scelta nuovamente quell'opzione. Prima di salvare,
chiudere il pannello conserva l'esito persistente precedente.

Riapertura, nuovi esiti e timing condividono una transazione SERIALIZABLE. Una
ricevuta immutabile conserva gli esiti prima e dopo e impedisce che una ripetizione
della stessa richiesta riapra una dichiarazione successiva. Nessun timing reale
viene cancellato correggendo un esito di mancato svolgimento.


## Presentazione e uscita

La scelta iniziale della Sessione attività e il riepilogo Non svolta non hanno
il separatore sotto l'intestazione: questo resta solo nel riquadro espanso con
gli intervalli. Il footer è sempre visibile e propone Annulla accanto a Salva
registrazioni quando ci sono modifiche. Annulla chiude come la X, senza scrivere
le bozze o ritirare gli esiti persistenti; durante il salvataggio è disabilitato
come la X.

La sezione Sessioni non svolte presenta le secondarie in righe rientrate con
raccordi laterali, sia per la cascata della principale sia per l'elenco dinamico
sotto gli intervalli. Se l'elenco è vuoto, l'intera sezione è assente:
nessun titolo, contenitore o messaggio «Nessuna Sessione non svolta». Rimuovere
l'ultimo tratto assegnato a una secondaria la fa ricomparire e ripristina la sezione.
Una principale senza secondarie non mostra il riquadro né dopo Registra né dopo
Non svolta. Le righe conservano il comando Correggi quando previsto;
i raccordi sono decorativi e non introducono espansioni o nuove azioni.


Il riepilogo Non svolta è sotto il nome della principale o secondaria, nella
stessa colonna a sinistra; Correggi/Annulla resta a destra. Per gli intervalli
già registrati, date e orari sono sotto l'etichetta Intervallo, allineati a
sinistra, con Correggi a destra. Stato e orari non occupano una colonna centrale
la cui posizione varia con il nome. Queste rifiniture non cambiano la bozza,
la persistenza o le regole operative. La suite autenticata su `c14c19f51`
include i controlli di allineamento e del riquadro vuoto prima/dopo Salva;
l'esito e i suoi limiti sono riportati in testa.


## Eliminazione di una registrazione dal pannello

Regola approvata il 13 dicembre 2026: il popup prepara la rimozione; **solo
Salva modifiche la rende definitiva**. Vale nel pannello Registrazioni delle
Sessioni e in Modifica attività, per tentativi reali (conclusi, attivi o in pausa)
e registrazioni Non svolta. La conferma legge l’impatto corrente, ma non scrive.
Il testo chiarisce «La registrazione verrà eliminata quando salvi le modifiche».
Le righe rimosse dalla bozza tornano disponibili secondo la struttura corrente;
un riepilogo indica quante eliminazioni devono ancora essere salvate.

Il footer espone Annulla e Salva modifiche; nel pannello registrazioni Salva è
disabilitato senza modifiche. Annulla e X, con dati pendenti, chiedono se scartare
e chiudono solo dopo conferma: conservano tutti i dati persistenti, comprese le
registrazioni di cui era stata preparata l’eliminazione. Un cronometro eliminato
in bozza continua sul server fino al salvataggio; lo scarto non deve ricrearlo.
Annulla della singola correzione continua a riguardare soltanto quella riga.

Correggi/Annulla ed Elimina restano affiancati sullo stesso intervallo. La
principale reale resta protetta dalle registrazioni secondarie: preparare prima
le rimozioni delle secondarie sblocca la scelta della principale nella stessa
bozza. Il server cancella gli esiti e i tentativi secondari selezionati prima
delle principali. Nessuna cascata automatica elimina timing reali secondari.
La rimozione esplicita di Non svolta sulla principale mantiene invece la sua
cascata di riapertura. Le definizioni delle Sessioni rimangono configurate,
salvo una loro ulteriore rimozione esplicita in Modifica attività.

Le eliminazioni viaggiano nella stessa transazione SERIALIZABLE delle altre
modifiche: batch delle registrazioni per timing/esiti e atomic-edit per dati,
piano, obiettivi e impostazioni dell’Attività. Un rifiuto annulla anche tutte le
eliminazioni e conserva la bozza. Sono verificati owner, impronta delle
registrazioni reali e degli esiti (anche i timestamp Non svolta), ordine
principale/secondarie e fingerprint dell’intera richiesta. La ricevuta del Save
conserva la risposta accettata: un retry identico non ripete le cancellazioni e
non elimina registrazioni aggiunte dopo il primo salvataggio.

Le eliminazioni restano riferite alla sola Attività/istanza: non sono estese
alle altre istanze selezionando un ambito di serie. La conversione a una nuova
ripetizione usa una capability separata; se è richiesta insieme a eliminazioni
pendenti, il pannello chiede prima di salvare queste ultime, senza scritture
parziali. La configurazione e gli esiti rapidi esterni ai due editor conservano
i propri confini operativi.

Implementazione candidata: migrazione 196, nuova ricevuta owner-scoped e token
completo delle registrazioni; client API rigenerato. Le verifiche locali e le
prove PostgreSQL/browser ancora necessarie sono registrate nella mappa operativa.
