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
| F06 | Abitudine salvata direttamente, senza un turno sorgente | Orario adottato (U, habit_ref, version), tipo, condizione, minuto civile 0–1439, politica di fuso, decorrenza. Unicità dello stato adottato corrente per tipo e condizione alla stessa data. Il puntatore odierno alla dichiarazione non va trasformato automaticamente |
| F07 | Esclusione oraria su attività | Riutilizzare activity_preference per le dimensioni già abilitate. Vincoli nativi in Temporal. Per nuovi divieti dichiarare semantica di inizio, occupazione o copertura prima di accettarli |
| F08 | Rilevazione non associata a un obiettivo e distinto episodio | Identità di Observation se compatibile con le regole del dominio. Tabella tipizzata per misura, unità, metodo e istante. Episodio separato con inizio, modalità del termine e riferimenti probatori. Percorso sensibile bloccato, nessuna migrazione proposta per attivarlo |
| F09 | Due beni omonimi e un prestito che attraversa il giorno bersaglio | Ruolo di risorsa (U, resource_ref) legato a un’identità nativa già individuata ove disponibile, relazione (U, relation_ref, version), ruolo della persona, risorsa, intervallo e modalità. Evento di acquisizione distinto. Vietata la fusione automatica di due risorse per marca |
| F10 | Finestra disponibile | Vista di Temporal con zona, intervallo coperto, revisione e completezza. Niente tabella personale delle finestre libere usata come verità corrente |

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
| Rilettura di un orario | Verifica del ramo e ricevuta sorgente, come nel candidato | La risalita ricorsiva cresce con la profondità. Raggruppare per chat e testa, senza saltare la revoca |

Con N versioni della persona, k risultati e d dipendenze raggiungibili, obiettivo per accesso indicizzato selettivo vicino a log(N)+k, ritiro proporzionale agli archi raggiunti. Non sono garanzie del planner. L’intersezione fra due assi temporali, selettività, visibilità MVCC e profondità della linea richiedono misure. Esempio di dimensionamento puramente aritmetico — 20 osservazioni al giorno per dieci anni di 365 giorni danno 73.000 osservazioni prima delle versioni. Tre archi ciascuna danno 219.000 collegamenti. Per lo spazio misurare heap, indici, TOAST, WAL, repliche e picco di ricostruzione separatamente. Nessuna stima in byte senza campioni.

In una fase successiva confrontare 1, 5 e 10 anni, soggetto molto attivo e dati concentrati, letture fredde e calde, concorrenza e ritiro di una radice dominante. Rilevare p50/p95/p99, righe esaminate, buffer, query per pagina, lock, ritardo di invalidazione e costo di scrittura. Usare piani e misure sulla versione candidata. Se l’indice non migliora il caso vincolante o penalizza le scritture oltre il budget concordato, non promuoverlo.

## Conservazione e uscita

| Classe | Termine proposto | Dopo il termine |
|---|---|---|
| Candidato transitorio | Fine del compito o scadenza della proposta | Distruggere payload e copie, nessuna promozione differita |
| Dichiarazione dipendente | Prima tra perdita definitiva della fonte, comando di ritiro e limite autorizzato | Togliere puntatore, correzione dipendente e derivati senza prova alternativa |
| Scelta autonoma o storico richiesto | Durata per famiglia dichiarata e modificabile ove consentito | Rimuovere materiale e derivati identificabili secondo policy. Scadenza di applicabilità e cancellazione restano distinte |
| Cache, indice, sintesi | Entro il limite più restrittivo delle fonti e della finalità | Interdire subito, bonificare e verificare. Ricostruire solo da fonti correnti |
| Ricevute e soppressioni | Minimo necessario per replay, ritiro e difesa dal ripristino, con limite definito prima dell’attivazione | Eliminare o rendere irreversibilmente anonimo secondo obblighi applicabili |

Definire per ogni nuova famiglia tempi effettivi, responsabile, esportazione, finestre delle copie e verifica della cancellazione prima di abilitarla. Nessun termine commerciale o legale inventato. Una copia antecedente a una cancellazione rimane isolata finché il confronto indipendente dei ritiri non permette la riapertura.
