# 46.8 · Risoluzione dei riferimenti e rettifica

[HLD](../45-personal-knowledge-hld/07-identita.md) · [Radici e aggregazione](04-acquisizione.md) · [PK80–89](../47-personal-knowledge-integration/06-prove.md)

## K27 · Chiavi e stati

Preservare separatamente riferimento nativo (proprietario, ambito, produttore, tipo, ID stabile ed eventuale incarnazione), versione del record, menzione (atto e sua parte), radice del contributo K14 e decisione di risoluzione. Un ID riutilizzabile senza incarnazione o garanzia di continuità non è una chiave forte. Il nome mostrato non entra nelle chiavi.

La richiesta interna dichiara soggetto, ruolo cercato, tipi ammessi, istante e uso. Il server determina il perimetro. La risposta interna indica esito, riferimento autorizzato se risolto, base minima, revisione e impieghi ammessi. Esiti distinti — diretto, riconciliato, scelta limitata al turno, ambiguo, sconosciuto, incompatibile. Per un chiamante privo di diritto rendere indistinguibili assenza e inaccessibilità. Non creare identità al solo passaggio di una menzione.

## K28 · Generare e giudicare candidati

Nel [candidato](../../../workstreams/44-implementation-plan/registro.md#fonti-identita) la chiave esatta di confronto dei titoli dell’agenda usa NFC, confronto Unicode senza distinzione di maiuscole e nuovamente NFC. Il titolo visualizzato resta quello nativo. Per le letture di attività e serie in Home valgono le regole del rispettivo proprietario per la scelta univoca. Nel contratto generale anche il confronto senza diacritici produce solo candidati. Una scelta circoscritta lega menzione, incarico, versione del riferimento e perimetro corrente.

Nel [contratto di lettura](../../../workstreams/44-implementation-plan/registro.md#parti-e-fonti) ogni autorizzazione del produttore riguarda una chiave e una versione, una persona, un ruolo, uno scopo e un intervallo semiaperto. Filtrare prima del confronto dei nomi e prima di percorrere un eventuale collegamento. Una scelta vale per la menzione e l’offerta completa ancora identica. Una chiave non accessibile produce lo stesso esito di una inesistente. Per un insieme riconciliato conservare le chiavi originali senza eleggere un indirizzo di scrittura. Ricontrollare le autorizzazioni e la revisione prima della consegna.

1. Limitare prima per proprietario, autorizzazioni attuali, tipo compatibile, ambito e intervallo ricercabile. Se manca un legame tra gli ambiti, fermarsi. Non trasferire dati di terzi a servizi di riconciliazione.
2. Verificare chiave nativa e risoluzioni accettate ancora valide. Una contraddizione strutturale sospende l’associazione anche a fronte di una chiave nota. Un nome cambiato da solo non è una contraddizione.
3. Per fallback, recuperare per alias autorizzato, forma Unicode normalizzata e contesto esplicito, poi eventualmente similarità. Preservare la forma originale nella fonte. Usare ordinamento stabile per classe di evidenza, riscontri indipendenti e chiave opaca. Limite di ricerca raggiunto significa insieme incompleto. Anche un unico candidato testuale rimane una proposta.
4. Vietare equivalenza se esiste un veto, se le classi non coincidono o se la grana è diversa. Un’assegnazione puntuale vincola soltanto la menzione. Per l’aggregazione ricontrollare separatamente le radici K19.
5. Se la parte irrisolta è obbligatoria, restituire la minima richiesta di chiarimento utile. Se è facoltativa, omettere il legame senza produrre valori inventati. Un rinvio non incrementa alcuna confidenza.

## K29 · Accettazione consistente

Per ogni scrittura il proprietario vincola il mandato al comando esatto, alla persona, alla sessione e alla revisione della politica. Valutarlo prima di leggere la popolazione e dopo aver acquisito i blocchi. Intervallo UTC con fine esclusa, verificato con l’orologio del database anche dopo la scrittura. Il rifiuto tardivo annulla gli effetti nella stessa transazione. Per scollegare due estremi è ammesso solo il legame positivo esplicitamente identificato. Conservare prove e veti. La ricevuta di una ripetizione esatta non autorizza una nuova modifica.

Prima di uscire dalla transazione, ricontrollare la ricevuta esatta e [confrontare l’intera popolazione risultante](../../../workstreams/44-implementation-plan/registro.md#verifica-riletture) con quella prevista. Verificare identità native, etichette autorizzate, ruoli, prove e archi indipendentemente dall’ordine restituito. Una differenza a parità di revisione invalida la decisione. Annullare la scrittura anche quando il chiamante gestisce localmente il rifiuto.

Il [contratto del proprietario](../../../workstreams/44-implementation-plan/registro.md#rilettura-personale) lavora su una popolazione completa per scopo e intervallo di validità. La transazione serializza sulla persona anche in assenza di archi. Il produttore deve autorizzare la decisione, conservare le identità native, cambiare revisione a ogni variazione rilevante e registrare ricevuta e invalidazione con la scrittura condizionata. Un riinvio identico non ripristina una decisione ritirata. Il ritiro della base di un veto sospende la proiezione, senza impedire altri ritiri. Una richiesta differita comporta una nuova lettura. Un risultato calcolato prima del ritiro non può essere promosso.

Relazione logica con ID decisione, estremi originari, ambito, tipo, base, validità, autore autorizzato, momento di registrazione, revisione attesa, stato e decisione eventualmente rettificata. Vincolo di unicità per coppia ordinata e decisione attiva nello stesso perimetro e intervallo. Tenere distinti i ruoli nelle relazioni asimmetriche. Prevedere accesso per entrambi gli estremi e per fonte da ritirare.

Nella stessa unità atomica verificare idempotenza e versioni, serializzare gli insiemi coinvolti in ordine stabile, rileggere i membri e applicare i veti tra **tutti** i membri. Se l’insieme cambia, ripetere da una nuova lettura. Bloccare A=B e B=C quando A e C sono distinti. Una conferma non supera un veto senza revoca esplicita. Per collegamenti estesi mostrare le conseguenze prima della conferma. Se il perimetro non è verificabile per intero, rinviare la riconciliazione. Registrare decisione e invalidazione insieme. Una rappresentazione canonica è una proiezione ricostruibile, mai il solo indirizzo di scrittura.

**[Rilettura del proprietario](../../../workstreams/44-implementation-plan/registro.md#indice-riconciliazione).** Dopo l’avanzamento della revisione ricontrollare il mandato del comando originale e l’assenza dell’indice nella nuova revisione. Distinguere indice invalidato e indice valido su un insieme vuoto. Dopo la ricostruzione verificare chiave completa e rappresentante per ogni elemento, indipendentemente dall’ordine. Se una delle verifiche fallisce, annullare la scrittura anche quando il chiamante gestisce localmente il rifiuto.

## K30 · Separazione e propagazione

La [proiezione locale](../../../workstreams/44-implementation-plan/registro.md#fonti-identita) ricostruisce le componenti dalle decisioni fornite dal proprietario per uno scopo e una revisione. Restituisce il percorso superstite e sospende un’attribuzione comune divenuta incerta. Interrompe il calcolo quando manca la base di un veto. Il [coordinamento delle decisioni](../../../workstreams/44-implementation-plan/registro.md#rilettura-personale) verifica su PostgreSQL il veto transitivo, i riinvii e l’aggiornamento dell’indice tramite un proprietario sintetico. La persistenza delle relazioni di prodotto richiede ancora il comando nativo autorizzato.

Revocare il legame, chiudere la generazione di lettura interessata e ricostruire le componenti dalle sole decisioni superstiti ammesse. Restituire al solo proprietario nativo la revisione risultante, gli elementi interessati e l’eventuale percorso superstite. Finché rimane un percorso ammesso, gli estremi restano associati. Non recidere altri legami e non chiedere una partizione. Nessuna comunicazione alla persona, neppure se la separazione risulta completa. Riassegnare automaticamente solo record con bersaglio originario univoco. Quelli introdotti sulla vista comune senza base sufficiente restano in attesa. Non clonarli in entrambi i gruppi.

Ripetere il confronto della popolazione dopo la pubblicazione dell’indice e prima della consegna di una lettura. Una pubblicazione incoerente deve essere annullata nella propria transazione. Il [controllo del coordinatore](../../../workstreams/44-implementation-plan/registro.md#verifica-riletture) resta interno e silenzioso anche con un percorso indiretto superstite.

Per il conteggio considerare insieme tutte le copie ammesse dello stesso episodio. Se dopo la separazione le loro origini ricadono in componenti diverse, sospendere i totali interessati. Conservare il conteggio delle componenti indipendenti. La ripetizione di una vista coerente non incrementa il totale.

Ricalcolare attribuzioni, conteggi, proposte, ricerche, spiegazioni e lavori dipendenti. Durante il ricalcolo servire il nativo autorizzato o astenersi. Invalidare anche le decisioni sostenute solo da una prova ritirata. Un riferimento esplicito ancora valido conserva il proprio significato. Verificare con casi etichettati per omonimia, alfabeti e copie la copertura dei candidati, separatamente dalla precisione delle associazioni accettate e dalla percentuale di rettifiche recuperabili.

### Dove fissare i vincoli fisici se emerge una necessità di persistenza

Usare la chiave U di [46.5](05-persistenza-ingressi.md) su entrambi gli estremi. Per un primo collegamento tra una riga di strumento e una sessione introdurre la relazione presso il proprietario dell’associazione con i due riferimenti verificabili. Per una riconciliazione tra due identità dello stesso tipo usare riferimenti di quel tipo e proibire il collegamento a sé. Non creare una tabella di coppie di stringhe con destinazioni arbitrarie. Unicità dell’arco e assenza di ciclo non garantiscono da sole la compatibilità transitiva dei gruppi.

Per un primo archivio personale piccolo la scelta più semplice è serializzare la riconciliazione sulla revisione del perimetro di risoluzione di U e tipo. La scrittura condizionale su quella revisione deve fallire se è cambiata dalla lettura dei membri. Questo copre anche il caso di due gruppi ancora privi di relazioni. Non basta bloccare gli archi già esistenti. Se si misura contesa rilevante, passare al blocco delle singole componenti con ordine stabile, rilettura e nuova verifica dei collegamenti incrociati. Conservare il caso PK86 come vincolo di equivalenza tra i due metodi.
