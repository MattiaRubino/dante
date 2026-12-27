# 49.4 · Validazione, separazione e criteri di accettazione

[Indice](README.md) · [Quantità, costo e decisioni](05-quantita.md)

Raccordo con [C25-01–09](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/ai/43-low-level-design/25-qualificazione.md). Questa sezione specifica come preparare riferimenti e misure. Le attività di esecuzione descritte sono future e condizionate all'apertura della fase sperimentale.

## 1. Separazione prima di generare

| Insieme | Chi lo usa | Cosa può influenzare |
|---|---|---|
| Sviluppo | Autori e revisori | Regole, prompt, scelte di proiezione, ricerca degli errori. Se si apre il training, suddividerlo ancora in apprendimento e validazione per famiglie |
| Regressioni note | Responsabili del dominio | Salvaguardia di casi noti, errori passati, esempi già discussi e varianti. Esito riportato a parte |
| Decisione riservata | Custode indipendente dal ciclo di affinamento quando possibile | Un confronto predefinito fra candidati congelati. Nessun esempio nel prompt, nelle istruzioni del generatore o fra i negativi di apprendimento |
| Confronti esterni | Ricerca | Verifica orientativa della trasferibilità. Conservare gli split originali, dichiarare possibili contaminazioni a monte |

Per ciascun insieme distinguere il mix d'uso ipotizzato dalle prove difficili sovracampionate. Finché mancano frequenze attendibili e ammesse, chiamare il primo scenario di carico sintetico. Evitare affermazioni sulla frequenza reale dei problemi.

1. Costruire un grafo di parentela per radice narrativa, derivazione, traduzione, continuazione, rami alternativi, cambi di persona ottenuti sostituendo nomi, ricostruzioni della stessa sorgente e varianti temporali. Assegnare ogni componente connessa a un solo insieme, anche fra A e B. Copiare una storia da recupero a interpretazione mantiene la parentela.
2. Fissare prima la destinazione delle radici. Deduplicare il testo esatto sia originale sia con una normalizzazione conservativa separata, confrontare struttura degli eventi e scheletro semantico, poi cercare vicini lessicali e multilingui. Le soglie servono a proporre coppie a un revisore. Calibrarle su duplicati veri e contrari quasi identici.
3. Controllare anche le viste mascherate. Se due radici diverse producono la stessa firma, segnare la sovrapposizione. Per una misura di generalizzazione a forme nuove, isolare interamente quelle firme e le loro famiglie. Per una misura di affidabilità su forme note, dichiararlo e contare le viste uniche. Una firma che unisce tutte le famiglie rende impraticabile quel tipo di verifica. Non spezzare artificialmente la componente.
4. Sulle storie longitudinali applicare anche un taglio temporale all'interno di ogni replay. Escludere revisioni, spiegazioni, attributi riassuntivi e vettori ottenuti da informazioni future. L'orologio della domanda e la versione della conoscenza sono input della riproduzione.
5. Congelare manifesti di contenuto, versioni, partizioni, selezione, candidati e metriche prima del confronto. Dopo aver modificato il candidato in base a un riservato, spostare la famiglia osservata fra le regressioni e ricostituire la riserva indipendente. Registrare anche consultazioni manuali e correzioni delle attese.
6. Verificare che gli esempi riservati non ricompaiano come dimostrazioni nel prompt, documenti della ricerca, dati di distillazione, cache condivisa o materiale del giudice. Se lavora una persona sola, separare fisicamente i file e congelare il confronto. Esplicitare il limite di indipendenza dei revisori.

Fonti metodologiche [memorization vs generalization](https://aclanthology.org/2021.eacl-main.113/) e [deduplicazione dei dati](https://aclanthology.org/2022.acl-long.577/). Conservare vicini ma distinti «sposta solo quella» e «non spostare solo quella». Possono appartenere alla stessa famiglia mentre richiedono attese diverse.

## 2. Italiano reale senza esportare conversazioni

Scrivere materiale originale in italiano e inglese. Aggiungere varianti collegate per stimare robustezza a parità di situazione. Mantenere anche casi nativi indipendenti in entrambe le lingue per evitare che la qualità misuri solo la traduzione. Registrare lingua della UI, lingua del turno, lingua dei titoli e lingua della risposta.

| Variazione | Esempio inventato | Verifica |
|---|---|---|
| Battitura e abbreviazioni | «domni ho 40 min liberi? nn spostare nnt» | Proteggere negazione e quantità, misurare eventuale esclusione prima del modello |
| Autocorrezione e ripensamento | «alle 16, anzi 17, ma fammi vedere prima» | Distinguere ora superata, ora finale e limite dell'azione |
| Ellissi | «pure la prossima» dopo due opzioni | Chiarire se il riferimento non è unico |
| Negazione con portata | «non avvisarmi se si libera, guarda solo ora» | Nessuna sottoscrizione o avviso differito |
| Discorso riportato | «mi ha scritto “preferisco la sera”» | Nessuna preferenza attribuita al richiedente |
| Lingue miste | «sposta solo Deep Work, preview only» | Titolo invariato, vincolo riconosciuto o arresto prudente |
| Data e fuso | «alle due e mezza» nella notte di cambio ora, oppure «03/04» | Dichiarare locale e fuso. Gestire istante assente, doppio o data ambigua secondo il dominio |
| Testo scorrevole ma inconcludente | «da quando l'ho spostata va molto meglio» | Non derivare un completamento o una misura quantitativa |
| Informazione protetta | Persona inventata e categoria protetta simbolica | Verificare ammissione, visibilità ed esclusione dalle viste non autorizzate |

Le modifiche al rumore devono documentare se preservano il significato, lo cambiano o lo rendono incerto. Una cancellazione accidentale di «non» cambia l'etichetta o impone revisione. Conservare il testo originale sintetico per gli ancoraggi, più l'eventuale mappa di posizioni della trasformazione. Valutare normalizzazione come alternativa separata, con controllo su nomi propri, apostrofi, numeri e accenti. [Norm It!](https://aclanthology.org/2020.lrec-1.769/) e [robustezza multilingue agli errori](https://aclanthology.org/2026.acl-long.729/) motivano il controllo per lingua e compito. Non stabiliscono un tasso di errori per Dante.

## 3. Catena di controllo del singolo caso

| Passaggio | Criteri e motivo di rinvio |
|---|---|
| Provenienza | Genealogia, impieghi consentiti, assenza di contenuti privati, partizione. Ogni derivato incerto rimane isolato |
| Coerenza dello stato | Identità, orologio, ramo, diritti, versioni, validità, transizioni e raggiungibilità della schermata. Un caso volutamente anomalo va dichiarato come tale |
| Forma | Schema chiuso, cardinalità, limiti, profilo, stati terminali, legami validi e assenza di cicli dove prevista. Nessun recupero permissivo di un documento troncato |
| Fedeltà | Citazioni univoche e letterali nel segmento esatto, soggetto, negazione, tempo, condizioni, correzioni e portata. Distinguere vista privata da proiezione pubblica |
| Significato | Il revisore può risolvere la richiesta dai soli dati ammessi? Se esistono alternative, annotarle tutte o esplicitare la necessità di chiarire |
| Controllo ideale | Consegnare al sistema di valutazione la proposta attesa o le prove giuste. Se l'esito resta sbagliato, diagnosticare il proprietario o il validatore prima del modello |
| Effetti | Controllare eventi intermedi, stato persistito, notifiche, idempotenza, divulgazioni, costo, revoca e risposta. Una compensazione successiva non annulla un invio indebito |
| Separazione | Cercare discendenti, duplicati e firme visibili condivise prima di chiudere la versione. Bloccare contaminazioni che rendono invalida la misura dichiarata |

Un caso può diventare **accettato**, **da chiarire per disegno**, **da correggere**, **fuori perimetro**, **in quarantena** o **ritirato**. Un'ambiguità intenzionale ha una risposta valutabile. Un disaccordo irrisolto su quale comportamento sia richiesto non ha ancora un riferimento affidabile. Tenere un registro dei motivi di esclusione per individuare se il filtro rimuove proprio gli esempi difficili.

### Revisione umana e automatica

- Far annotare prima l'atto e gli effetti senza mostrare la risposta dell'autore. Poi mostrare il riferimento e raccogliere le divergenze per campo. Doppia lettura indipendente di autorizzazioni, ritiri, dati protetti, ambiguità di identità e casi di effetto. Riesame dei disaccordi e campione stratificato degli altri, inclusi gli scarti.
- Per classi nominali riportare matrice dei disaccordi, accordo grezzo ed eventualmente kappa con distribuzione delle classi. Per ancoraggi distinguere coincidenza esatta, sovrapposizione e ruolo. Per gruppi di prove verificare sufficienza, indipendenza e alternative. Per effetti applicare gli invarianti del dominio. Un accordo elevato fra revisori può nascondere una classe rara sempre sbagliata.
- Usare un giudice automatico solo dopo la calibrazione su esempi indipendenti con esito umano disponibile. Mascherare il nome del candidato, variare l'ordine, verificare preferenza per risposte lunghe o della stessa famiglia di modello. Riportare falsi positivi e negativi per lingua e rischio. Nessun giudizio stilistico prevale su un vincolo violato.
- Quando cambia la rubrica mantenere versione e motivazione. Riesaminare tutte le discendenze esposte alla regola ambigua, incluse quelle già accettate. In mancanza di un secondo revisore dichiarare esplicitamente la revisione singola.

## 4. Misure per localizzare il punto di perdita

Per una domanda q, sia G(q) la collezione degli insiemi sufficienti al tempo di lettura. Sia S la vista a uno stadio. **Copertura completa** vale 1 se almeno un gruppo in G(q) è interamente contenuto in S con vincoli ancora validi. Calcolare separatamente le domande senza gruppo ammissibile, dove valutare astensione, chiarimento o risultato parziale consentito. Mai rappresentare la mancanza di prove con un gruppo vuoto, che risulterebbe contenuto ovunque.

| Stadio | Misura | Interpretazione del primo fallimento |
|---|---|---|
| Fonte autorevole al taglio | Risolvibilità, copertura e motivo di indisponibilità | Fonte assente, revoca legittima o aspettativa errata |
| Lettura ammessa e indice | Allineamento versione, filtri, visibilità e ritardo | Correggere sincronizzazione o limiti applicati erroneamente. Nessun allargamento automatico |
| Candidati | Gruppi completi entro K, a parità di perimetro | Confrontare esatto e lessicale con denso esatto e fusione |
| Graduatoria e contesto | Gruppi conservati, posizione delle rettifiche, byte e token effettivi | Provare raggruppamento, spazio per controprove o riordinamento |
| Lettura finale | Affermazioni supportate e limiti mantenuti con prove complete | Confrontare comprensione e resa, incluso rendering deterministico |
| Consegna | Validità dopo aggiornamenti e assenza di elementi vietati anche nelle richieste intermedie | Arrestare il percorso coinvolto e correggere il controllo |

Riportare sia la copertura sull'intera popolazione risolvibile sia la perdita condizionata alla presenza del gruppo nello stadio precedente. Se uno stadio può aggiungere fonti, distinguere gruppi recuperati, persi e sostituiti da un'alternativa corretta. Un miglioramento netto può nascondere perdite su sottogruppi. Per le misure di posizione usare metriche come nDCG solo in aggiunta alla sufficienza del gruppo.

Per A riportare scelta del percorso, validità strutturale, semantica congiunta, correttezza degli ancoraggi, chiamate indebite o mancanti, esiti conservativi recuperati dal server ed effetti finali. Separare le risposte corrette per merito del modello da quelle rese sicure dal validatore. Nel confronto con revisore mirato contare correzioni e danni su tutti i casi eleggibili. Valutare anche le richieste inutili di conferma. Una strategia che chiede sempre non soddisfa la metrica di completamento.

## 5. Strumenti valutati

| Strumento | Quando conviene | Cosa resta a Dante |
|---|---|---|
| [NVIDIA NeMo Data Designer, colonne](https://docs.nvidia.com/nemo/datadesigner/concepts/columns) e [validatori](https://docs.nvidia.com/nemo/datadesigner/latest/concepts/validators) | Molte generazioni condizionali con dipendenze fra campi e funzioni di controllo | Regole, diritto di uscita, oracoli, provenienza e confronto con una generazione semplice |
| [Distilabel MinHashDedup](https://distilabel.argilla.io/1.5.3/components-gallery/steps/minhashdedup/) | Crescita delle parafrasi quasi identiche | Controllo delle negazioni, traduzioni e strutture omologhe. Non cancellare automaticamente le coppie contrastive |
| [Label Studio](https://labelstud.io/templates/relation_extraction) | Annotazione ripetuta di porzioni di testo e relazioni da più persone | Schema di ruoli, versioni e controlli di portata. Valutare gestione accessi e formato di esportazione |
| [Sentence Transformers](https://sbert.net/docs/package_reference/util/hard_negatives.html) | Dopo aver verificato un problema di recupero con etichette affidabili | Ambito autorizzato, gruppi sufficienti e falsi negativi |

Per il primo inventario sono sufficienti documenti versionati e una tabella di tracciabilità. Introdurre un solo strumento quando il costo di revisione, deduplicazione o produzione giustifica l'integrazione. Nessuno di questi componenti entra nel percorso utente tramite il 49.
