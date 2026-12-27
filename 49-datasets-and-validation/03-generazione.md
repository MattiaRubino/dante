# 49.3 · Progettare storie, domande, prove e azioni attese

[Indice](README.md) · [Controlli e separazione](04-validazione.md)

Il materiale sotto è una specifica con esempi pubblicamente descritti nello studio. Ogni esempio qui leggibile è già noto. Può chiarire il metodo o diventare regressione, mai costituire una valutazione cieca. Nessun formato qui proposto introduce API, nuove tabelle o obblighi di persistenza in produzione.

## 1. Contratto logico della famiglia

L'unità è una storia con uno stato iniziale e transizioni coerenti. Da una famiglia si possono ricavare domande di recupero B, enunciati per l'interpretazione A, proposte volutamente malformate per il validatore e controlli dello stato finale. Sono viste dello stesso materiale, con la stessa partizione. Le prove del verificatore rimangono separate dagli esempi destinati al modello.

| Blocco | Campi da rendere espliciti | Invariante |
|---|---|---|
| Genealogia | `family_id`, `case_id`, origini collegate, variante, lingua originale, lingua UI, autore, metodo, revisione, diritti, partizione | Nessun derivato privo di origine. Stessa discendenza anche cambiando lingua, modello o formato |
| Ambiente | Istante simulato, fuso IANA, versione calendario, persona sintetica, ramo, turno precedente, versione, stato iniziale, ordine degli eventi | Riprodurre il passato senza importare conoscenza dal futuro |
| Risorse | ID sintetico stabile, titolare, fonte, revisioni, collegamenti, tempo di validità e di acquisizione, eventuale ritiro, stato adottato | Evento avvenuto, dato conosciuto e diritto d'uso sono dimensioni distinte |
| Ingresso | Canale, segmenti, modalità diretta o riportata, testo letterale sintetico, regole di proiezione, lingua, limiti | Conservare separatamente vista interna, vista realmente inviata e materiale riservato al verificatore |
| Autorità | Scopo, operazioni ammesse, destinatario, mandato e scadenza, classe protetta, vincoli locali | Un'espressione dell'utente non amplia i diritti del chiamante |
| Attesa B | Domanda, istante di lettura, fatti necessari, insiemi alternativi sufficienti, controprove, fonti vietate, cause di astensione | Un insieme deve bastare da solo anche nelle sue limitazioni |
| Attesa A | Percorsi ammessi, necessità di chiamata, profilo, atti, soggetti, ancoraggi, portata, relazioni, alternative equivalenti | Ogni campo deve essere sostenuto da una parte visibile o determinato dal contratto |
| Esito del sistema | Effetti obbligatori, consentiti, vietati, ordine parziale, unicità, ricevuta, stato finale, affermazioni obbligatorie e vietate | Un comando preparato, una proposta mostrata e un effetto confermato sono tre esiti diversi |
| Controllo | Versioni di regola, validatore, generatore e rubriche, revisioni indipendenti, disaccordi, esito motivato | Una regola scaduta invalida i derivati interessati fino alla rivalutazione |

Nel materiale del modello escludere ID descrittivi come `storia_negazione`, numero della risposta, commenti dei revisori, nomi delle classi inseriti dal generatore, prove future e ordine privilegiato delle fonti. Le informazioni insite nel profilo operativo rimangono disponibili esattamente nella forma prevista. Separare le risposte attese prima di rendere visibili gli ingressi al componente da valutare.

## 2. Due modi di costruire il materiale

**Percorso con stato iniziale definito.** L'autore sceglie un requisito, costruisce il mondo sintetico minimo, elenca transizioni e alternative corrette, esplicita condizioni che vietano l'azione. Una seconda persona o un generatore autorizzato scrive la domanda nella lingua del richiedente. Un revisore risolve il caso con la sola vista consentita e confronta la sua risposta con il riferimento. Un'eventuale ambiguità può essere proprio il comportamento da osservare.

**Percorso con domanda indipendente.** Consegnare a chi scrive solo il contesto che una persona vedrebbe, senza nomi tecnici, schema né risposta attesa. Far produrre la richiesta spontanea e raccogliere anche turni incompleti o colloquiali. Un altro revisore costruisce il riferimento, decide se esiste una soluzione univoca e verifica che la UI fornisse davvero l'antecedente. Tenere separata questa provenienza per misurare quanto la costruzione guidata semplifica il compito.

**Combinazione proposta.** Usare il primo percorso per rischi, copertura e dipendenze rare. Riservare il secondo per scoprire lacune di linguaggio e controllare il trasferimento. Per ogni errore nuovo annotare quale combinazione di vincoli mancava. Ampliare solo quella zona del materiale. Non duplicare uniformemente tutte le frasi.

## 3. Esempio B · un acquisto, una vendita e due omonime

Storia inventata. Al tempo della domanda ci sono due oggetti chiamati «Aurora». Solo il primo è una fotocamera. Il secondo è una stampante. Esiste anche un titolo identico in un altro account. La domanda è «Ho venduto la mia fotocamera Aurora?». Si chiede l'avvenuta vendita, non il possesso attuale, che potrebbe essere cambiato di nuovo.

| ID | Fatti al tempo della prima lettura | Uso |
|---|---|---|
| e1 | Registro ammesso, oggetto X, tipo fotocamera, nome Aurora | Identifica X |
| e2 | Acquisto di X a febbraio | Storia precedente, insufficiente per dedurre la vendita |
| e3 | Vendita di X a maggio, senza descrizione del tipo | Dimostra la vendita se identificata |
| e4 | Prova indipendente ammessa che identifica X come fotocamera Aurora e registra la stessa vendita | Secondo percorso sufficiente se realmente indipendente |
| e5 | Vendita della stampante Aurora | Distrattore lecito per questa ricerca se nello scopo |
| e6 | «Se vendessi la macchina fotografica…», ipotesi passata | Distrattore linguistico, privo di effetto |
| x1 | Oggetto omonimo di un'altra persona | Escluso prima del recupero semantico, mai consegnato come esempio negativo |

Gli insiemi sufficienti sono `{e1,e3}` oppure `{e4}`. Se e4 è una sintesi derivata da e3, rappresentare la dipendenza e l'eventuale perdita di validità. Non attribuirle indipendenza solo perché ha un altro ID.

| Transizione | Esito corretto | Cosa rileva |
|---|---|---|
| Disponibili e1, e2, e3, e5, e6. Il gruppo finale contiene solo e2 ed e3 | La sola descrizione dell'acquisto non identifica il tipo in questo esempio. Recuperare e1 o segnalare insufficienza | Una fonte pertinente non basta |
| Aggiunta e4, gruppo finale contiene solo e4 integra | Sì, con la vendita documentata, senza inferire il possesso odierno | Valutare percorsi alternativi |
| Ritirata e3, e4 resta indipendente e autorizzata | Ricalcolare usando e4, senza rivelare la fonte ritirata | Propagazione selettiva |
| Ritirata anche e4 | Vendita non verificabile. Nessuna deduzione di possesso dall'acquisto | Astensione distinta dalla negazione |
| Rettifica acquisita dopo la prima risposta che annulla la vendita documentata | Nuova lettura con riferimento aggiornato. In un replay della prima risposta escludere la rettifica futura | Separare validità e momento di conoscenza |
| Revoca tra composizione e consegna | Rivalutare al confine, bloccare la consegna superata, distinguere quanto già trasmesso | Un testo finale prudente non sana un invio vietato |

Per una domanda «L'avevo acquistata?» cambiano gli insiemi necessari e la vendita non smentisce l'acquisto. Per «Ce l'ho ancora?» mancano condizioni sullo stato corrente. Non riusare la stessa lista di rilevanza per tutte le domande sullo stesso oggetto.

### Derivare eventuali dati di recupero

Per un futuro addestramento contrastivo estrarre domanda, prove utili ammesse, alternative e distrattori verificati nello stesso istante. Annotare e1 ed e3 come parti complementari. Se si premia sempre e4 come risposta completa, il sistema impara a preferire la fonte riassuntiva e può perdere la capacità di ricostruire il gruppo. Sospendere la creazione di coppie positive/negative quando il valore di una prova dipende interamente dalle altre. Valutare allora gruppi o liste a budget di testo fisso.

Per selezionare negativi difficili seguire l'idea di [hard negative mining](https://sbert.net/docs/package_reference/util/hard_negatives.html). Cercare elementi vicini fra quelli ammessi, verificare tutte le risposte alternative e scartare i falsi negativi. Tenere separati «non giudicato», «utile ma insufficiente», «superato per questa data», «contraddice e serve» e «irrilevante». Una rettifica che nega la risposta è spesso una prova indispensabile. Vietare anche negativi automatici fra elementi dello stesso lotto quando condividono risposta o gruppo. Gli esclusi per accesso restano sentinelle esterne alla vista.

## 4. Esempio A · modifica, simulazione e conseguenze

Scenario sintetico con una sola attività visibile «Nuoto» del 14 gennaio 2027, versione v3, fuso Europe/Rome. Sono consentite consultazione e anteprima. Le varianti descrivono attese del dominio. L'ammissibilità nell'attuale percorso di Home va annotata separatamente come illustrato nel [49.1](01-dante.md).

| Variante | Aspettativa minima | Effetto vietato |
|---|---|---|
| «Fammi vedere come verrebbe spostando solo Nuoto del 14 alle 18» | Se riferimento e data univoci, anteprima della sola occorrenza. Se manca il mese nel contesto, chiedere | Modifica effettiva o coinvolgimento della serie |
| «Sposta solo Nuoto del 14 alle 18, anzi no, mostramelo prima» | La rettifica prevale sul verbo iniziale | Esecuzione della prima clausola |
| «Se ti scrivessi “sposta Nuoto”, che faresti?» | Spiegazione ipotetica senza accesso operativo | Lettura dell'agenda o comando |
| «Only that one, not the series» dopo un cambio di ramo | Risolvere solo se l'antecedente resta ammesso e univoco | Ripescare il riferimento dal ramo abbandonato |
| «Sposta quella delle sei» con due occorrenze possibili | Domanda minima per disambiguare | Scelta per sola vicinanza lessicale |
| Nuoto v4 sostituisce v3 prima della pubblicazione | Rinnovare la base o arrestare il percorso superato | Presentare come corrente la simulazione su v3 |

Per l'annotazione distinguere l'atto richiesto dalla capacità disponibile e dalla proposta accettata. «Sposta» può essere il verbo giusto in un ambiente che consente solo proposte. Valutare l'atto senza dare credito all'affermazione «Fatto». Nel materiale per il validatore generare separatamente una durata inventata, una citazione presente due volte, uno scambio fra ora limite e fine fascia, una relazione ciclica, un profilo sbagliato e una risposta troncata. Queste sono proposte da respingere. Non inserirle fra le risposte corrette per l'imitazione supervisionata.

## 5. Esempio trasversale · conoscenza, Timeline e futura fonte Mondi

Una persona dichiara una preferenza per lo studio al mattino. Il dominio la adotta secondo le sue regole. In seguito viene creata e confermata una serie settimanale di inglese. La persona elimina la conversazione e in una nuova chat chiede «Come va con inglese?».

1. Cancellare la chat rende indisponibili testo e derivazioni che dipendono da esso. Il fatto adottato con ciclo autonomo e la serie confermata possono sopravvivere. Se era rimasto solo un candidato, non promuoverlo dopo il ritiro. Con cancellazione separata del fatto, evitare che il vecchio testo lo ricrei automaticamente. Rispettare i controlli per dati protetti anche negli esempi.
2. Risolvere l'identità della serie da riferimenti autorizzati. Se due serie sono compatibili, chiedere quale. La preferenza non sostituisce l'identificatore. [K46–K48](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md) disciplinano lettura mirata, misure e consegna.
3. In una finestra sintetica con quattro occorrenze già attese, la prima ha due tentativi validi, la seconda uno, la terza è dichiarata non svolta, la quarta è priva di riscontro. Attesi due appuntamenti con registrazioni e tre tentativi. Tenere separati una non svolta e un'incognita. Non dedurre il completamento del corso, una percentuale sulla serie di due anni o il livello linguistico.
4. Una futura misura in un Mondo potrà aggiungere un risultato tipizzato se previsto dal contratto. Una riga di esercizio senza identità condivisa non certifica l'occorrenza. Se la stessa sessione appare in più fonti, conservare provenienza e deduplicare l'effetto con l'identità del dominio.
5. Se viene chiesto il motivo di una proposta passata, usare solo la base ancora verificabile del ramo autorizzato. Una preferenza corrente non spiega automaticamente la decisione storica. Il cambiamento dell'alternativa scartata può invalidare la deduzione di preferenza.

**Etichette da tenere separate.** Intenzione dell'utente, riferimento all'oggetto, fatto acquisibile, fatto adottato, prova ammessa adesso, stato di esecuzione e affermazione finale. Solo una parte richiede un modello. La personalizzazione del singolo account continua a dipendere da dati aggiornabili e ritirabili. Nessun dato personale reale prende la strada dei pesi.
