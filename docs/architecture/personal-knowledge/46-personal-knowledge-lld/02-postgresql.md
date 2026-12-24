# 46.2 · Dati, vincoli e costo di lettura

[Contratti](01-contratti.md) · [Dictionary e codice](../47-personal-knowledge-integration/01-inventario.md) · [Casi](03-accettazione.md)

Il confronto è statico su file versionati, senza interrogare cluster. I nomi PK proposti sotto sono identificatori logici di progetto. Nessuna tabella aggiunta. Per i nomi fisici esistenti prevale il Dictionary del candidato.

[Estensione per i tre ingressi e la riconciliazione degli episodi](05-persistenza-ingressi.md)

## Confine di riuso

| Struttura corrente | Lettura e mutazione | Limite da rispettare |
|---|---|---|
| account_profile | Chiave account_ref, aggiornamenti controllati per revision. Profilo corrente e indicazione di rilevazioni datate | languages non è un esame. height_reported_at e weight_reported_at non creano una serie di osservazioni, né autorizzano uso sanitario |
| account_application_context | Legame account/persona, fuso, preferenze, memory_paused, memory_revision, memory_generation, chat_summaries e declaration_control | Il documento di controllo ha versione e vocabolario chiusi. Non inserirvi storico di beni, esami o testo libero |
| activity_preference | Chiave account_ref, self_person_ref, field_ref. Righe per target, dimension, livello weekly, origine, disposition, since_at, ends_at, confirmed_at e generation | Separare durata, fascia di inizio ed esclusioni. Non imporre unicità per sola attività. Una modifica futura può coesistere con quella corrente |
| memory_support | Chiave del campo più turn_ref, origine root_ref, scopo e generazione. Indici per radice e turno | Legame esplicativo verso una regola indipendente. Non basta per fonti prive di turno o con requisiti congiunti |
| memory_receipt | Chiave account_ref, self_person_ref, request_ref, unicità di generazione, impronta, azione, revisione, data ed eventuale chat_result | Testimone minimo di ripetizione. Non trasformarlo in archivio delle frasi |
| observation | Solo observation_ref nell’identità canonica | Ogni uso richiede contenuto nativo, proprietario e controlli. Non dedurre il soggetto dal suo UUID |
| temporal_objective_observation e valutazione | La migrazione 125 collega una rilevazione tipizzata all’obiettivo, produce lo stato di valutazione e avanza la storia corrente | La valutazione resta nel dominio dell’obiettivo. Una prova superata non diventa automaticamente competenza generale |
| temporal_constraint | constraint_ref con subject_native_ref e stati separati | Il soggetto nativo è un’attività o un evento. Non attaccare un vincolo della persona a un evento artificiale |

Per F05, `confirmed_at` è il momento in cui il proprietario accetta il campo. La dichiarazione diretta ammessa può bastare. La ricevuta del medesimo turno, la versione adottata e il collegamento al campo rendono verificabile la fonte senza creare una proposta artificiale. Per la decisione su una proposta si verificano anche il legame al turno precedente e il suo bersaglio.

Per una preferenza il candidato filtra per conoscenza e decorrenza, ordina tramite massimo fra decorrenza e conferma con generazione a spareggio, quindi verifica il termine del vincitore. Invertire l’ordine fra selezione e scadenza rischia di riattivare un’eccezione superata. La funzione è specifica di questa famiglia.

## Proposta di estensione minima per famiglia

Prima riusare i lettori dei proprietari. Aggiungere una struttura solo quando esiste un comando manuale con ciclo di vita, autorizzazione, rimozione e prova di necessità. I riferimenti dei nuovi aggregati includono sempre la coppia verificata account_ref e self_person_ref, qui abbreviata con **U**. Una FK composta deve legare U alla coppia del contesto, poi U e l’identità al rispettivo proprietario. Chiavi opache UUID, revisione monotona per aggregato, tempi assoluti con fuso, date civili conservate separatamente se significative. Nessuna FK generica a un nome di tabella controllato dal client.

| Famiglia | Caso che giustifica l’estensione | Forma logica proposta e vincoli |
|---|---|---|
| F01 | Aggiornamento del dato corrente | Conservare Account. Se occorre una serie di rilevazioni, passare al proprietario di F08 con autorizzazione separata. Non duplicare il profilo |
| F02 | Totale autodichiarato privo di sessioni native | Pratica dichiarata (U, report_ref, version), attività o argomento identificato, quantità decimale non negativa, unità, periodo e precisione, origine. Un totale ignoto non vale zero. Nessuna sessione fittizia |
| F03 | Due abilità della stessa lingua con valutazioni diverse | Competenza (U, skill_ref), codice o riferimento locale. Valutazione (U, assessment_ref, version), skill_ref, dimensione, scala e versione, valore nel dominio della scala, metodo, data, emittente ammesso, eventuale validità. FKs tipizzate separate per risultati nativi. Nessuna unicità sul solo livello |
| F04 | «Mi interessa la fotografia» indipendente da una chat | Interesse (U, interest_ref, version), tema controllato o etichetta privata, modalità dichiarata, stato e periodo. Le intenzioni di giornata restano nel turno, salvo comando nativo. Evitare fusioni per semplice somiglianza del testo |
| F05 | Regole di durata e fascia già disponibili | Estendere solo se una nuova dimensione ha semantica, UI e controllo autonomi. Vietato convertire la regola in modifica della serie |
| F06 | Abitudine personale salvata da dichiarazione ammessa o inserimento diretto | Una voce corrente per U, tipo e condizione. Valore in minuti civili, revisione e generazione, eventuale spiegazione separata. [Transizione D1](#d1) |
| F07 | Esclusione oraria su attività | Riutilizzare activity_preference per le dimensioni già abilitate. Vincoli nativi in Temporal. Per nuovi divieti dichiarare semantica di inizio, occupazione o copertura prima di accettarli |
| F08 | Rilevazione non associata a un obiettivo e distinto episodio | Identità di Observation se compatibile con le regole del dominio. Tabella tipizzata per misura, unità, metodo e istante. Episodio separato con inizio, modalità del termine e riferimenti probatori. Per le dichiarazioni sanitarie applicare il [contratto protetto D5](#d5) |
| F09 | Due beni omonimi e un prestito che attraversa il giorno bersaglio | Ruolo di risorsa (U, resource_ref) legato a un’identità nativa già individuata ove disponibile, relazione (U, relation_ref, version), ruolo della persona, risorsa, intervallo e modalità. Evento di acquisizione distinto. Vietata la fusione automatica di due risorse per marca |
| F10 | Finestra disponibile | Vista di Temporal con zona, intervallo coperto, revisione e completezza. Niente tabella personale delle finestre libere usata come verità corrente |

<a id="d5"></a>

## D5 · Contratto del proprietario protetto F08

[Decisione e condizioni di apertura](../47-personal-knowledge-integration/03-consegna.md#d5) · [Regola di dominio](../45-personal-knowledge-hld/02-decisioni.md#d5). La scelta corrente è in [memory_health_permission](../../../database/dictionary/tables/memory_health_permission.json), revisioni 226–227. Nessuna autorizzazione iniziale implicita. La revisione è assegnata dal server. Ogni richiesta deve corrispondere alla versione precedente. Il riinvio dell’ultima operazione identica restituisce lo stesso risultato. La sospensione conserva le voci e nega l’uso, la riattivazione richiede la revisione sospesa, la revoca con eliminazione richiede conferma esplicita. Il controllo della versione impedisce di riaprire un lavoro anteriore a una pausa. Dichiarazioni e vincoli richiedono persistenza e qualificazione separate.

| Oggetto | Identità e controlli obbligatori |
|---|---|
| Autorizzazione | Persona e account verificati dal server, scopo specifico, versione dell’informativa, destinatario, stato, istante e revisione. Prova separata e minimale della scelta. Non basta il permesso di leggere la chat. Nessun recupero di dichiarazioni precedenti all’autorizzazione |
| Dichiarazione | Chiave propria e revisione corrente per soggetto, dimensione e ambito. Distinguere autore, soggetto, istante dichiarato, periodo applicabile e termine ignoto. Valore tipizzato protetto, senza copia del turno. Legame facoltativo e ritirabile con la fonte. Nessuna cancellazione in cascata dalla chat verso il dato D1 |
| Vincolo | Versione e dipendenza dalla dichiarazione, validità, forza, scopo, destinazione consentita e stato delle eventuali prove. Nessuna duplicazione come preferenza ordinaria. Un conflitto irrisolto impedisce l’uso positivo. Correggere una voce invalida le precedenti proiezioni |
| Ritiro | Controllare identità, permesso, versione e generazione sotto lock prima di scrivere. Una sola ricevuta per operazione, senza testo sanitario. Alla revoca interrompere ogni uso dipendente anche in lavori pendenti e copie da ripristinare. La rimozione della singola voce e la revoca dello scopo sono operazioni diverse |

Lettori e scrittori qualificati verificano lo stesso soggetto e scopo. Isolare i dati anche nei backup e nelle esportazioni. Non propagare contenuto o indizi a titoli, estratti, sintesi, ricerca ordinaria, telemetria, registri di errori, suggerimenti non autorizzati o richieste a modelli esterni. Verificare anche la risposta progettata, la cache e l’effetto dell’ordinamento. La riattivazione non autorizza il rilascio di vecchie risposte. Prima dell’apertura reale verificare il ciclo delle chiavi, la scadenza delle copie e il ripristino dopo ritiro.

**Controllo temporale interno.** [health_constraints.py](../../../../apps/backend/src/dante/modules/memory/health_constraints.py) opera sulla proiezione tipizzata di una sola proposta destinata alla persona. Prima di accedere alla fonte verifica scopo, destinatario, sessione e revisione del permesso sotto il lock del titolare. Ricontrolla alla consegna e richiede che soggetto, revisione dell’alternativa, versione della prova e finestra corrispondano. Il produttore locale deve consegnare insieme le controprove, risolvere la versione delle singole dimensioni e proteggere la base fino all’uso nella stessa transazione. Una nuova transazione richiede la stessa verifica.

Una misura puntuale non diventa un intervallo. Confrontare gli estremi in UTC dopo la risoluzione civile. Gli intervalli hanno termine escluso. Per l’intermittenza valgono soltanto gli episodi coperti. La continuità richiede una dichiarazione esplicita, il termine ignoto sospende il giudizio quando pertinente. Un limite vincolante incompatibile esclude l’alternativa. Conflitto, incompletezza e base superata sono distinti. L’assenza di conflitto o di una regola applicabile non attesta sicurezza. La sorgente di confronto e le chiavi restano sintetiche. La chat ordinaria, il pianificatore e i fornitori non ricevono dichiarazioni.

**Persistenza F08, revisione 229.** [Il servizio interno](../../../../apps/backend/src/dante/modules/memory/health_store.py) accetta dichiarazioni tipizzate della persona autenticata su sé stessa. L’account identifica l’autore e la persona corrente è il soggetto. Il produttore di prova risolve dimensione, ambito e valore in codici opachi. L’istante della dichiarazione è distinto dal periodo di validità. Una voce intermittente comprende solo gli intervalli espliciti ordinati e senza sovrapposizioni. La rappresentazione attuale non importa misure cliniche, diagnosi, messaggi o collegamenti alla fonte.

Sotto il lock della persona e dell’autorizzazione, la scrittura controlla la revisione del permesso e quella dell’intera raccolta. La correzione indica l’identità corrente e mantiene dimensione e ambito. Una creazione duplicata nello stesso ambito fallisce. La [voce](../../../database/dictionary/tables/memory_health_statement.json) contiene una busta AES-256-GCM con nonce casuale di 96 bit e vincolo autenticato su versione, scopo, account, persona, voce e revisione. Oltre 4096 byte la scrittura fallisce prima di modificare il database. La [ricevuta](../../../database/dictionary/tables/memory_health_receipt.json) conserva richiesta, generazione, revisione e due autenticazioni HMAC-SHA-256 con chiave distinta da quella di cifratura e prefissi separati per richiesta e raccolta. Un riinvio identico con permesso ancora corrente restituisce soltanto la revisione originaria. Una chiave riutilizzata con contenuto diverso viene rifiutata. L’autenticazione dell’insieme precede la decifratura e individua anche una voce mancante.

La gestione personale resta possibile in pausa per consultazione ed eliminazione confermata. La revoca confermata rimuove ricevute e voci in un’unica transazione, senza dover decifrare le voci. Sopravvive la decisione di revoca. Il [manifesto v7](../../../../apps/backend/src/dante/modules/memory/evidence.py) vincola anche le due relazioni. La rilevazione di un ripristino integrale superato richiede un riferimento indipendente aggiornato. Vedere la [procedura di aggiornamento](../../../database/README.md#protected-self-declarations).

Il confronto locale lega le prove alla versione della singola voce e alla proposta completa, compresa la revisione della raccolta. Prove discordanti sulla stessa revisione producono conflitto. L’assenza di prove su un intervallo rilevante lascia il risultato incerto. Una correzione invalida la proposta precedente. Restano da qualificare ingresso e proiezioni effettive, gestione delle chiavi, rotazione, custodia indipendente e ritiro dalle copie secondo il 47.

## Versioni e prova

Per un proprietario nuovo, adottare identità stabile e stati revisionati con vincolo univoco (U, id, versione). Registrare predecessore dello stesso aggregato, istante accettato, posizione nella sequenza e tipo di cambiamento. La validità del mondo è un punto, un intervallo o una regola civile esplicita. La validità della versione per ricostruzioni è delimitata dalla sua sostituzione. Per una rettifica parziale preservare i segmenti esterni. Una nuova misura crea un’identità diversa. Per oggetti con storia autonoma già presente riusare il loro riferimento materiale.

Per una deduzione effimera restituire la base con il risultato e rivalutarla prima dell’uso. Se deve sopravvivere al turno, conservare **per tipo di derivato** il riferimento di gruppo e archi verso versioni native con FK verificabili. Tutti gli archi necessari di un gruppo sono congiunti. I gruppi sufficienti sono alternativi. Indice inverso per U, versione sorgente, derivato. La mancanza di un arco richiesto invalida il gruppo anche se il valore calcolato sembra corretto. La semplice cancellazione a cascata di un arco non deve rendere più facile soddisfare il gruppo.

Per un rifiuto durevole servono famiglia, bersaglio, dimensione, tipo di disposizione, epoca di efficacia e versione del significato. Un cambio di tassonomia deve migrare i divieti con precedenza. Se la corrispondenza è incerta sospendere la deduzione. Non conservare il valore rifiutato per riconoscerlo. Anche un riferimento di soppressione può essere personale e richiede finalità e tempi propri.

## Vincoli e concorrenza PostgreSQL

- Controlli di riga per unità, codici ammessi, valori finiti, estremi coerenti, combinazioni tra modalità e termine. Intervallo delimitato non vuoto. Un estremo assente richiede motivo esplicito.
- Unicità parziale sulla sola versione corrente quando la storia ha effettivamente una testa unica. Per segmenti adottati incompatibili valutare esclusione GiST su U, oggetto, dimensione, condizione e intervallo sovrapposto solo per l’insieme corrente. Verificare classi di operatori ed eventuale dipendenza da btree_gist. Senza supporto serializzare sul proprietario e controllare la sovrapposizione nella stessa transazione. Consentire più prove divergenti.
- Bloccare con ordine coerente con i percorsi nativi. Evitare un nuovo ordine globale inverso fra chat, contesto e radice Temporal. Se una fonte è occupata, riportare indisponibilità e invalidare conferme dipendenti. Nessuna attesa di rete sotto lock.
- Il ruolo applicativo legge solo il perimetro necessario. Verificare SELECT e scritture, vincoli compositi, percorso dei worker e ripristino. Se si impiega RLS controllare proprietario, FORCE, BYPASSRLS, uso del pool e pulizia del contesto a fine transazione. Normalizzare conflitti FK e unicità che rivelerebbero altri soggetti. RLS non sostituisce le autorizzazioni per scopo.

## Storico pluriennale e budget

| Domanda | Piano di accesso candidato | Peggioramento da misurare |
|---|---|---|
| Voce attuale | B-tree con prefisso U, chiave naturale, data e versione decrescenti. Limitare alle dimensioni richieste | Molte correzioni passate o future rendono costoso filtrare prima del limite |
| Vista personale | Pagina stabile per U e chiave di ordinamento con id finale. Il candidato mostra 25 attività per pagina | Nuova revisione durante lo scorrimento. Rifiutare cursore obsoleto |
| Piano su intervallo | Prefiltrare bersagli e intervalli, includere lo stato precedente all’inizio e tutte le variazioni interne | Una sola riga più recente non copre il periodo. Evitare una query per giorno |
| Ripresa dopo ritiro | Indice inverso sugli archi, attraversamento deduplicato con limite di lavoro e continuazione | Molti derivati da una fonte. Blocco immediato anche se la bonifica è asincrona |
| Rilettura di un orario | Chiave personale, revisione, condizione e controllo per scopo | Nessuna scansione del ramo. Verificare accesso al turno solo per consultare la fonte facoltativa |

Con N versioni della persona, k risultati e d dipendenze raggiungibili, obiettivo per accesso indicizzato selettivo vicino a log(N)+k, ritiro proporzionale agli archi raggiunti. Non sono garanzie del planner. L’intersezione fra due assi temporali, selettività, visibilità MVCC e profondità della linea richiedono misure. Esempio di dimensionamento puramente aritmetico — 20 osservazioni al giorno per dieci anni di 365 giorni danno 73.000 osservazioni prima delle versioni. Tre archi ciascuna danno 219.000 collegamenti. Per lo spazio misurare heap, indici, TOAST, WAL, repliche e picco di ricostruzione separatamente. Nessuna stima in byte senza campioni.

In una fase successiva confrontare 1, 5 e 10 anni, soggetto molto attivo e dati concentrati, letture fredde e calde, concorrenza e ritiro di una radice dominante. Rilevare p50/p95/p99, righe esaminate, buffer, query per pagina, lock, ritardo di invalidazione e costo di scrittura. Usare piani e misure sulla versione candidata. Se l’indice non migliora il caso vincolante o penalizza le scritture oltre il budget concordato, non promuoverlo.

## Conservazione e uscita

| Classe | Termine proposto | Dopo il termine |
|---|---|---|
| Candidato transitorio | Fine del compito o scadenza della proposta | Distruggere payload e copie, nessuna promozione differita |
| Dichiarazione salvata | Ritiro della voce, cancellazione che la include o termine autorizzato dalla famiglia | Eliminare la voce e invalidare i derivati privi di base. La cancellazione della chat recide soltanto la provenienza conversazionale e le copie del dialogo |
| Scelta autonoma o storico richiesto | Durata per famiglia dichiarata e modificabile ove consentito | Rimuovere materiale e derivati identificabili secondo policy. Scadenza di applicabilità e cancellazione restano distinte |
| Cache, indice, sintesi | Entro il limite più restrittivo delle fonti e della finalità | Interdire subito, bonificare e verificare. Ricostruire solo da fonti correnti |
| Ricevute e soppressioni | Minimo necessario per replay, ritiro e difesa dal ripristino, con limite definito prima dell’attivazione | Eliminare o rendere irreversibilmente anonimo secondo obblighi applicabili |

Definire per ogni nuova famiglia tempi effettivi, responsabile, esportazione, finestre delle copie e verifica della cancellazione prima di abilitarla. Nessun termine commerciale o legale inventato. Una copia antecedente a una cancellazione rimane isolata finché il confronto indipendente dei ritiri non permette la riapertura.

<a id="d1"></a>

## D1 · Rendere il dato indipendente dalla conversazione

[Decisione](../45-personal-knowledge-hld/02-decisioni.md#d1) · [K03, K04, K09](01-contratti.md) · [Verifiche](03-accettazione.md#d1) · [Consegna](../../../workstreams/44-implementation-plan/chiusura-ai-conoscenza.md#d1)

### Stato osservato e cambiamento richiesto

Alla base b57e99bcf la [registrazione](../../../../apps/backend/src/dante/modules/memory/owner.py) verifica il nuovo turno. Il [controllo v4](../../../../apps/backend/src/dante/modules/memory/declarations.py) contiene puntatori con chat, turno ed eventuale minuto corretto. La [cancellazione](../../../../apps/backend/src/dante/modules/chat/history.py) chiama `withdraw_chat`, che applica `forget_chat` e rimuove supporti. Lasciare un puntatore orfano o disabilitare la pulizia sarebbe errato. Occorre separare il **valore personale** dalla **facoltà di mostrare da dove proviene**. Per gli orari F06 la revisione 225 separa il valore corrente dal collegamento alla fonte. Il [lettore compatibile](../../../../apps/backend/src/dante/modules/memory/habits.py) `statement_v1` resta vincolato alla grammatica originaria durante la [conversione](../../../../apps/backend/src/dante/modules/memory/declarations.py) dei puntatori v1–4. Le nuove regole di ingresso non possono reinterpretare il passato. I valori già convertiti si leggono per versione semantica senza rianalisi del messaggio. Per le altre famiglie applicare i confini della tabella.

| Famiglia | Dove scrivere e leggere | Confini |
|---|---|---|
| F01 nome, appellativo | Riutilizzare il titolare di [account_profile](../../../database/dictionary/tables/account_profile.json) con revisione attesa. Distinguere given_name e alias | Identità di accesso intatta. Non sovrascrivere valori in conflitto con un’estrazione incerta. Rispettare i requisiti del profilo per rettifica e rimozione |
| F01 altezza corrente | height_cm, height_reported_at e revisione del profilo se consentito. Validare unità, precisione, soggetto e limiti del proprietario | La data di dichiarazione non dimostra l’istante della misura. Non creare uno storico F08 né modificare peso o altri campi |
| F06 orari abituali | Proiezione corrente tipizzata sotto il proprietario Memory. Mantenere in declaration_control esclusioni, rifiuti e stato di transizione | Conservare tipo, condizione e minuto effettivo anche in assenza di chat. Non dedurre un calendario, un fuso assoluto o una regola F05 |
| F05 preferenza adottata | activity_preference e supporti già previsti. Lasciare invariati i requisiti di adozione | Togliere i supporti conversazionali ritirati, conservare la preferenza e verificarne la validità |
| F08 informazione sanitaria | Solo il proprietario F08 con [controlli D5](#d5) | Nessun ripiego su alias, note, abitudini, indici o preferenze alimentari. Applicare D1 a ogni voce salvata |

### Modello fisico proposto per F06

1. Una relazione corrente specializzata, con FK composta a U e unicità su U, tipo, condizione normalizzata non nulla. Chiave stabile della voce entro U. Controllare i sei tipi e le quattro condizioni di C09-03, minuto intero 0–1439, revisione, generazione, istante del salvataggio, natura dichiarata o rettificata e versione semantica. Riutilizzare il tipo di revisione del proprietario. Niente testo, titolo, prompt, data di nascita ricavata, ID chat obbligatorio o storico implicito. Una nuova voce dopo oblio riceve una nuova identità.
2. Quando serve il rimando, usare una relazione esplicativa separata, univoca per voce e revisione, vincolata allo stesso proprietario e alla fonte valida. Dimostrare account e appartenenza del turno alla chat. La cancellazione di un estremo elimina il collegamento. Nessuna FK con cancellazione dalla chat al valore personale. Poiché il ritiro può essere logico, rimuovere esplicitamente il collegamento nella transazione di ritiro. Non riutilizzare i supporti destinati alle sole preferenze come archivio generico.
3. Per la consultazione singola usare la chiave personale. Per la cancellazione chat rendere individuabili i collegamenti per proprietario e origine. Controllare ruolo applicativo, worker, query incrociate e pool. Verificare il piano prima di aggiungere indici duplicati. Nessun campo di testo libero nel controllo delle politiche.
4. La ricevuta registra identità dell’operazione, esito, revisione e generazione minimi secondo K07. Non conservare il valore privato nella ricevuta per riproporlo dopo il ritiro. Verificare anche il contenuto della risposta memorizzata per replay. Aggiornare Dictionary, mapping, migrazione forward, autorizzazioni e contratto client solo al momento dell’implementazione.

### Ordine delle operazioni e concorrenza

- **Acquisizione.** Conservare i controlli di `register_declaration` sul turno originario, persona, ruolo, esclusioni, lingua, risoluzione e conflitti. Delimitare il punto di salvataggio con il commit del proprietario. Serializzare nel medesimo ordine dei lock di Home, rileggere permessi e versione prima di mutare. Registrare insieme valore, eventuale provenienza, revisione e ricevuta. Un timeout si riconcilia per operazione. Non affermare «salvato» per una proposta, un tentativo fallito o un candidato ancora in coda.
- **Corsa fra ingresso ed eliminazione.** Se il ritiro chat precede il commit ammissibile, il lavoro della chat non può più creare una voce. Se il salvataggio si è concluso prima, il ritiro recide solo il rimando. Usare l’ordine serializzato del proprietario, mai l’ora del dispositivo. Per il dato già salvato la correzione dal profilo aggiorna il valore sulla revisione attesa senza acquisire la conversazione o il turno. Solo un rimando ancora presente segue la nuova revisione per cascata. Se la chat o il turno sono occupati, omettere il titolo per la lettura corrente. Durante la conversione dei vecchi puntatori verificare tutte le fonti prima della prima scrittura e rinviare l’intero gruppo in caso di contesa. Verificare il conflitto sulla voce prima di confermare una correzione concorrente.
- **Lettura.** Controllare U, scopo, revisione, validità, esclusioni e destinatario sul dato personale. Caricare il testo solo in un’operazione distinta e autorizzata. Un riferimento assente o una chat occupata non oscurano il valore. La contesa sul dato personale non equivale ad assenza. Nella risposta al modello passano solo i campi pertinenti. Nessuna vecchia proiezione può sopravvivere a un cambio di account.
- **Cancellazione chat.** Mantenere il controllo di versione, l’invalidazione delle proiezioni in corso e la bonifica di supporti, ricerca e sintesi. La generazione tecnica può avanzare senza cambiare la revisione semantica del valore. Una lettura mista precedente va rifatta senza citazioni. Una stima basata soltanto su due voci personali ancora ammesse può essere ricalcolata. Una stima basata sul testo rimosso perde quel sostegno.
- **Oblio personale.** Usare l’identità della voce, il perimetro e la conferma previsti. Impedire che replay, indice, ripristino o ricerca nel dialogo ancora visibile forniscano di nuovo quel dato per personalizzazione. Conservare solo il controllo minimo ammesso contro la riacquisizione storica, senza il valore. Se non è possibile separare una copia mista, escluderla. Una nuova dichiarazione successiva è valutabile solo in assenza di divieti pertinenti. L’eccezione di ritiro immediato in C09-14 richiede la prova esatta dell’ultima scrittura intatta.
- **Ripristino.** Verificare separatamente ritiri del dialogo e della voce e revisioni successive alla copia. Una cancellazione del dialogo non deve cancellare la voce durante il ripristino. Il caso inverso non deve far riapparire il dato via conversazione. Se manca la versione personale corretta, sospendere quel riuso e riconciliare. Vietato rigenerarla da una chat eliminata.

### Transizione senza estrazione retroattiva

1. Inventariare lettori, scrittori e versioni 1–4 decodificabili, compresi ritiro, export, backup e client precedenti. Proteggere il passaggio da vecchi scrittori. Conservare esclusioni storiche, rifiuti e correzioni. Nessuna scansione delle chat per scoprire nuovi dati.
2. Per ogni U elaborare solo puntatori già ammessi con identità, ricevuta e versione interpretabili. Rileggere la fonte autorizzata con il lettore compatibile e preferire l’eventuale rettifica valida. Un blocco temporaneo richiede un nuovo tentativo. Un riferimento già ritirato non è recuperabile. Isolare i casi non dimostrabili, compresi rami inaccessibili, senza aggirare l’accesso. Registrare il limite senza contenuto privato.
3. Rendere idempotente la conversione per U, voce e revisione attesa. Sotto serializzazione riesaminare ritiri concorrenti. Completare il passaggio dei puntatori validi prima di attivare D1 per quel proprietario. Gestire la cancellazione concorrente nello stesso ordine, senza affidare la sopravvivenza a un lavoro successivo alla perdita della fonte. Non ritardare un ritiro richiesto per tentare di recuperare chat escluse.
4. Confrontare in sola lettura chiave, valore effettivo, correzioni e controlli prima del passaggio, poi distinguere la divergenza attesa in seguito all’eliminazione. Un unico scrittore per stato. I vecchi client devono tollerare l’assenza del rimando oppure essere esclusi dalla mutazione incompatibile. Dopo il primo salvataggio autonomo impedire il ritorno a un lettore che richiede quel turno. In emergenza sospendere nuovi ingressi e correggere in avanti mantenendo ritiro e gestione.
