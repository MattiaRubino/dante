# 15 · Planning Intelligence. Interpretare, pianificare, spiegare e ripianificare

21 dicembre 2026 · Ricerca sul candidato [50c1f97b8](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/docs/architecture/dante-ai-implementation-baseline-final.md) · Nessuna modifica applicativa

## 1. Il punto di partenza è cambiato

L'architettura AI-20 e il codice esaminato rendono superfluo progettare un secondo calendario AI. Il candidato ha già un percorso locale di pianificazione congiunta. L'area di studio più promettente è la traduzione affidabile di richieste colloquiali in condizioni esplicite, seguita dalla capacità di spiegare alternative e preservare quanto già accettato. Verifica statica riferita al commit, non attestazione di rilascio o superamento dei test.

| Passaggio | Riscontro |
|---|---|
| [Riconoscimento della richiesta](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/apps/backend/src/dante/modules/intelligence/application/week_intent.py) | Forme italiane e inglesi con date, fasce, durate e condizioni. Un linguaggio delimitato non garantisce comprensione di qualsiasi frase |
| [Lettura e proposta](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/apps/backend/src/dante/modules/chat/week.py) | Snapshot nel fuso effettivo, esclusione dei minuti passati, controlli sulla copertura. Una giornata di durata diversa da 24 ore o una sessione attiva oggi impediscono di certificare la disponibilità in quel percorso |
| [Motore](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/apps/backend/src/dante/modules/temporal/week_solver.py) | Da uno a sette giorni, da uno a dieci blocchi, tempi interi al minuto, intervalli opzionali e verifica indipendente. Un worker, seme fissato, tempo standard condiviso di 1,5 s e limite configurabile fino a 3 s |
| Conferma | Simulazione separata da proposta. La conferma identifica il piano. Nuova lettura, confronto dell'impronta, controllo degli orari scelti e dei comandi prima dell'applicazione. Una nuova ottimizzazione silenziosa cambierebbe l'oggetto confermato |

La [baseline](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/docs/architecture/dante-ai-implementation-baseline-final.md) riporta anche 260 griglie sintetiche già strutturate con 259 selezioni verificabili corrispondenti all'ordinamento di riferimento e un'astensione. Quella prova di selezione nativa non misura la comprensione della chat libera o il nuovo percorso congiunto. Riprendere separatamente i risultati per ogni commit.

## 2. Cosa vale la pena prendere dagli altri

- [Google OR-Tools, scheduling](https://github.com/google/or-tools/blob/main/ortools/sat/docs/scheduling.md) e [job shop](https://developers.google.com/optimization/scheduling/job_shop) mostrano intervalli, risorse non sovrapponibili e precedenze. Nel calendario personale ridurre la durata complessiva non è necessariamente utile. Lasciare un pomeriggio libero può valere più di terminare prima.
- [Timefold, ripianificazione](https://docs.timefold.ai/field-service-routing/1.36.x/real-time-planning/real-time-planning-minimize-disruption) distingue il blocco assoluto dal costo di spostare quanto già comunicato. Misurare il disturbo anche se la seconda soluzione ha più preferenze soddisfatte. Un vincolo di blocco esplicito deve comunque restare inderogabile.
- [Reclaim](https://help.reclaim.ai/en/articles/5108936-tasks-overview-protect-time-for-task-work-before-deadlines) espone durata minima e massima dei blocchi e data dalla quale iniziare. [Motion](https://www.usemotion.com/help/time-management/auto-scheduling/auto-scheduling-how-to-guide) descrive condizioni in cui una scadenza forte può portare fuori dall'orario assegnato. Per DANTE considerare una deroga solo quando esplicita e ammessa. Una scadenza importante non autorizza a sacrificare il riposo.
- [CalBench](https://arxiv.org/abs/2605.09823) studia il rapporto tra coordinamento, riservatezza e costo degli spostamenti con calendari privati. [PEARL e CalConflictBench](https://aclanthology.org/2026.acl-long.1547/) motivano una valutazione su sequenze di conflitti nel tempo. Adottare il problema di valutazione senza introdurre addestramento. Confrontare un piano ideale calcolato a posteriori con la soluzione possibile usando solo i dati che erano realmente disponibili.

## 3. Separare cinque problemi

1. **Intento.** «Vorrei studiare un po' di più» non stabilisce un minimo né autorizza una modifica. «Due volte 45 minuti» può generare blocchi indipendenti. Non equivale necessariamente a creare una serie permanente.
2. **Disponibilità.** Calcolare l'unione degli intervalli occupati. Un'attività 9–10 e una 9:30–10:30 occupano insieme 90 minuti. Se la stessa attività appartiene a due Mondi, contare l'intervallo una volta sola. Distinguere risorsa ignota da risorsa libera.
3. **Fattibilità.** Rispettare orari, blocchi, precedenze e minimi. Il tempo complessivo libero non basta a dimostrare la presenza di uno spazio continuo.
4. **Preferenza.** Ordinare solo soluzioni ammissibili. Conservare separati obblighi, copertura di facoltativi per rango e criteri flessibili. Un punteggio opaco potrebbe sacrificare un vincolo importante per molti guadagni marginali.
5. **Applicazione.** Una simulazione può essere utile anche se non si salva. Se l'utente accetta, applicare esattamente il piano verificato e comunicare eventuali impedimenti. Un piano previsto non produce minuti svolti o obiettivi raggiunti.

**Esempio colloquiale.** «Da lunedì vorrei fare inglese tre volte, magari la sera, senza toccare la palestra. Sabato parto». Risolvere il lunedì rispetto al fuso, chiedere durata se manca, distinguere tre sessioni da una ricorrenza, trattare la sera come preferenza. Non assumere indisponibilità per tutto sabato senza informazioni sufficienti. Presentare eventuali assunzioni della simulazione. La presenza di un'attività omonima non autorizza a modificarla.

## 4. Come funzionano le alternative e come verificarle

Nel solver osservato si massimizza la copertura dei blocchi facoltativi per rango, congelando gli ottimi dimostrati. La prima ricerca considera poi numero di spostamenti, distanza complessiva dagli orari originali, preferenze mancate, picco giornaliero e fasce interamente libere. La seconda può anticipare l'equilibrio oppure, se non vi sono spostamenti o preferenze da confrontare, concentrare i blocchi per liberare intere fasce. Le soluzioni devono avere la stessa copertura per rango. Il punteggio serve a evitare di esporre due scelte senza differenze significative sui criteri confrontati.

[Stati di CP-SAT](https://developers.google.com/optimization/cp/cp_solver). FEASIBLE indica una soluzione trovata senza certificazione dell'ottimo richiesto. UNKNOWN non dimostra l'impossibilità. Il codice candidato classifica entrambi come timeout nel passaggio che richiede ottimalità. Se il primo piano è completo e la seconda ricerca esaurisce il tempo, può mantenere il primo. Un'opzione futura da studiare è una modalità esplicitamente «fattibile, ottimo non provato», con audit indipendente. Non attribuirla al comportamento attuale.

### Micro-esperimento svolto separatamente dal prodotto

Due giorni ordinari, finestra 09:00–10:30, griglia semplificata di 30 minuti. A dura 30 minuti e parte il primo giorno alle 09:00. L'utente permette di spostarla. B richiede 60 minuti consecutivi solo il primo giorno. Nessuna pausa o altra occupazione. Enumerati i sei inizi di A e i due di B, eliminando le sovrapposizioni. Restano 8 combinazioni su 12.

| Gruppo | Combinazioni | Picco giornaliero | Spostamento di A |
|---|---:|---:|---:|
| A rimane alle 09:00, B alle 09:30 | 1 | 90 min | 0 |
| A alle 10:00, B alle 09:00 | 1 | 90 min | 60 min |
| A il secondo giorno, B il primo | 6 | 60 min | Da 1.440 a 1.500 min |

Il primo gruppo offre stabilità. Il secondo è dominato dal primo. Il terzo riduce il picco di mezz'ora e costa un cambio di giorno. Spiegazione proposta all'utente «Posso lasciare A dov'è e concentrare 90 minuti oggi, oppure spostarla a domani alle 9 e tenere oggi a 60 minuti». Questa enumerazione indipendente verifica il ragionamento su una griglia ridotta. Non è un'esecuzione di DANTE, che lavora al minuto.

### Un controesempio all'assegnazione greedy

A può occupare 9–10 o 10–11. B può occupare soltanto 9–10. Assegnare ad A il primo spazio libero elimina B inutilmente. Un'euristica che considera prima il compito più vincolato risolve questo esempio. Per una verifica più difficile riusare i casi della baseline in cui solo il quarto candidato di una stessa attività completa il piano. Misurare quante soluzioni si perdono tagliando le finestre prima della ricerca congiunta.

## 5. Spiegare un conflitto senza inventarne la causa

Esempio. Restano 45 e 75 minuti separati. Un compito da 120 minuti indivisibile non entra. Se l'utente autorizza due pezzi da almeno 60 minuti, ancora non entra. Se autorizza pezzi da almeno 45 minuti e non ci sono altri margini, 45 + 75 è fattibile. Se serve anche una pausa o un intervallo protetto, ripetere il calcolo con quei vincoli. Questa è una prova di design per un'eventuale suddivisione futura.

Per spiegare «perché non si può» identificare le condizioni violate dal candidato richiesto. Se il problema complessivo è dimostrato impossibile, simulare una modifica consentita per volta, senza salvarla. Una deroga sufficiente non è necessariamente l'unica causa. Verificare che l'alternativa proposta risolva il conflitto. Se due vincoli devono cambiare insieme, dichiararlo. Se termina il tempo, dire che la ricerca non è conclusiva. Mai proporre la rimozione automatica di un blocco protetto per ottenere una soluzione.

## 6. Pianificazione nel tempo e tra Mondi

Un programma da tre mesi può avere una traiettoria indicativa per settimane e un orizzonte breve per impegni precisi. Confrontare simulazione estesa e orizzonte mobile. Nel secondo caso fissare ciò che è stato accettato e riesaminare le scelte future soltanto al cambiamento di una condizione utile. Provare una settimana di confine in cui anticipare troppo un lavoro rende impossibile il successivo. Non concatenare orizzonti indipendenti e dichiarare fattibilità globale.

Una stessa passeggiata può contribuire a due obiettivi se entrambi i criteri lo consentono. Non crea due ore libere né dimostra un risultato non misurato. Se il tempo disponibile è 90 minuti e due Mondi chiedono 60 minuti obbligatori ciascuno, proporre alternative di rinvio. Se le priorità sono pari, verificare su più settimane se lo stesso Mondo rimane sistematicamente escluso. L'eventuale rotazione richiede una preferenza esplicita. Un interesse sensibile invisibile ad altri può apparire solo come tempo impegnato.

## 7. Prova comparativa

Confrontare prima soluzione valida, euristica con priorità ai blocchi più vincolati, candidato CP-SAT e riferimento esaustivo su griglie piccole. Tenere distinto il selettore B12 nel suo perimetro. Misurare prima il solver su input strutturati, poi l'interprete con input liberi e infine il percorso dalla Home. Per ogni errore identificare la prima divergenza fra richiesta, struttura interpretata, snapshot, soluzione, anteprima e stato dopo conferma.

- Provare 1 e 7 giorni, 10 e 11 blocchi, facoltativi di rango diverso, ripetizioni, precedenza assente, giornata piena, pausa ai bordi e riposo continuo.
- Variare fuso e transizioni dell'ora legale, sessione aperta, attività bloccata e occupazione incompleta. Verificare l'astensione prevista. Controllare che il testo non dica «impossibile» per una disponibilità ignota.
- Simulare correzione durante l'anteprima, conferma generica, cambio di piano, conferma duplicata e guasto al secondo passo. Controllare atomicità, assenza di doppio effetto e integrità degli impegni non coinvolti.
- Ripetere una sequenza di sei settimane con viaggio, cambio di priorità e rinvio. Misurare blocchi rispettati per rango, minuti spostati, appuntamenti toccati più volte, picco di carico, finestre libere, timeout, latenza e proposte superate.

**Decisione da discutere.** Preservare il calcolo locale già presente. Verificare prima la copertura linguistica e la qualità della spiegazione. Valutare poi suddivisione, ripianificazione stabile e orizzonti lunghi separatamente. Un nuovo motore ha senso solo se il limite osservato dipende dal calcolo e non dal linguaggio o dalla qualità delle fonti.
