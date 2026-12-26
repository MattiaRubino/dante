# 46.5 · Come salvare le informazioni senza duplicare i proprietari

[Persistenza delle famiglie](02-postgresql.md) · [K13–K22](04-acquisizione.md) · [Verifiche](06-casi-ingressi.md)

Disegno logico PostgreSQL da integrare solo dopo il confronto col Dictionary effettivo. U indica la coppia account e persona del contesto autenticato. Per tabelle preesistenti che espongono solo un riferimento nativo, risolvere la proprietà attraverso il percorso nativo. Non presumere che abbiano una chiave composta U.

## 1. Tre decisioni fisiche distinte

| Esigenza | Persistenza autorevole | Cosa riceve la conoscenza personale |
|---|---|---|
| Inserire una misura in uno strumento | Record tipizzato e versione del campo nello strumento, salvo misura già di proprietà nativa | Riferimento autorizzato e valore minimo al momento dell’uso |
| Riferire un fatto in chat | Turno secondo contratto chat. Se ammessa, voce tipizzata presso il proprietario | Valore personale indipendente e collegamento esplicativo revocabile secondo [D1](02-postgresql.md#d1) |
| Registrare una sessione, un risultato o la partecipazione | Stato materiale e cronologia del proprietario Temporal | Riferimenti, unità e copertura. Nessun clone del calendario |
| Rileggere lo stesso risultato in più viste | Relazioni della vista verso il proprietario | La stessa identità di episodio e contributo. Nessuna osservazione aggiuntiva |
| Prendere una decisione sulla base di più fonti | Decisione nel suo proprietario con riferimenti minimi alle versioni determinanti | Spiegazione revocabile secondo K06 e K10 |
| Rispondere più rapidamente su molti anni | Eventuale proiezione ricostruibile per un preciso caso d’uso | Solo aggregato qualificato, copertura, generazione e dipendenze |

**Primo livello senza nuove tabelle comuni.** Se la domanda si risolve dai proprietari a costo accettabile, acquisire la base verificata in memoria, comporre e scartare. Non memorizzare il contributo solo perché è transitato nel processo. Una nuova versione di un record nativo non richiede necessariamente una riga di memoria AI.

## 2. Lettori reali sul candidato e03d12949

| Percorso | Base disponibile | Limite da rispettare |
|---|---|---|
| [recording_evidence.recordings](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/temporal/recording_evidence.py) | Proprietà personale, radice di disponibilità, tentativi, versioni, segmenti attivi e casi saltati | Una sessione aperta va distinta da una chiusa. Nessun esito ricavato dal titolo |
| [recorded_total.aggregate](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/temporal/recorded_total.py#L23-L60) | Controlla session_ref, versioni discordanti, intervallo e pause. Separa aperte e concluse | Unicità della sessione non equivale a unione globale di attività concorrenti. Verificare chi ha composto l’insieme in ingresso |
| [session_execution_subject](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/session_execution_subject.json) e [session_planned_schedule_link](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/session_planned_schedule_link.json) | Soggetto dell’esecuzione e collegamento alla pianificazione | Una stessa collocazione non costituisce da sola identità di sessione |
| [Timing corrente](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/session_timing_current_history.json) e [pause](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/session_timing_pause.json) | session_ref, material_state_ref, intervallo di conoscenza e pause per versione | Rileggere lo stato corretto dopo una rettifica. Distinguere [istanti](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/session_timing_absolute.json) da [durata](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/session_timing_elapsed.json) |
| [Actual](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/actual_realization_state.json) e [base di sessione](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/actual_realization_session_basis.json) | Stato di realizzazione e riferimento alle sessioni con revisione | Una realizzazione derivata non raddoppia il numero dei contributi |
| [Partecipazione attesa](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/event_expected_participation.json) | event_ref, persona e requisito | Nessuna prova autonoma della partecipazione effettiva |
| [Misura obiettivo](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/temporal_objective_observation.json) e [storico della valutazione](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/docs/database/dictionary/tables/temporal_objective_evaluation_current_history.json) | Risultato tipizzato, valutazione e intervallo della sua validità nel sistema | Una rettifica può creare una nuova observation_ref. Trovare la versione che sostituisce la precedente nel contesto dell’obiettivo |
| [Validatore delle unità di sessione](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/temporal/objective_measurements.py) | Forme riservate per tempo attivo, trascorso, pausa e altre grandezze | Un numero uguale non implica unità, criterio o aggregazione uguali |
| [Dichiarazioni](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/declarations.py#L247-L303) e [ritiro delle fonti](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/src/dante/modules/memory/owner.py#L677-L712) | Collegamento al turno originale, linea corrente e ricevuta. Pulizia di riferimenti e supporti | Non generalizzare il meccanismo delle preferenze alle registrazioni prive di chat |

Il riferimento materiale della corsa comprende occasione, obiettivo e slot misurato quando presenti. La sostituzione è stabilita dalla storia del proprietario. Se un lettore non è in grado di ricondurre due observation_ref al medesimo risultato rettificato, il totale unificato resta sospeso. Vietato dedurre la continuità soltanto dalla data. La [migrazione 125](https://github.com/MattiaRubino/dante/blob/e03d12949aaef80755d2a86aa3c13a04ca23af1e/apps/backend/migrations/versions/20261008_125_b14_objective_corrections.py#L484-L508) mostra perché non basta contare righe nella tabella delle osservazioni.

## 3. Estensioni condizionali e chiavi

Nomi di lavoro da discutere col proprietario dello schema. Non introducono un archivio universale. Attivare ciascuna estensione solo se manca un equivalente nel futuro modulo e il caso associato la richiede.

| Struttura logica | Chiave e dati minimi | Quando serve |
|---|---|---|
| Definizione del campo nel produttore | U, strumento, field_ref, versione. Tipo chiuso, semantica, precisione, soggetto, stadio, operatore e politica | Primo strumento configurabile con dati destinati ad altro uso. FK alla versione esatta, mai solo al nome |
| Stato della singola registrazione | U, voce, versione. Riferimento a esecuzione e definizione, istante effettivo, data di registrazione, predecessore, grana | Un produttore senza stato nativo equivalente. Conservare valori tipizzati nel proprietario |
| Associazione di episodio per famiglia | U, relazione, revisione. Due estremi tipizzati con ruolo, prova di decisione, stato e decorrenza | Una corsa libera viene riconosciuta come la stessa corsa nativa. Nessuna FK polimorfica verso tabelle arbitrarie |
| Disposizione di utilizzo | U, famiglia, campo o definizione, scopo, epoca, versione della politica, eventuale termine | Una decisione durevole richiede più granularità dei controlli esistenti. Se basta il controllo di famiglia riusarlo |
| Riferimenti di una proiezione specializzata | U, periodo, identità dell’aggregato, generazione, contributo. Relazioni tipizzate alle basi e indice inverso | Il costo della rilettura o il ritiro di aggregati persistenti lo esige |
| Stato di avanzamento | U, proiezione, partizione del produttore, epoca, cursore completo e generazione pubblicata | Proiezioni asincrone. Un cursore della chat non copre le sessioni né viceversa |
| Segnale durevole di modifica | Proprietario, partizione, epoca, identificativo, revisione, ambito da invalidare, motivo chiuso | Scrittura e proiezione separate nel tempo. Preferire l’infrastruttura di lavoro esistente se soddisfa K07–09 e K22 |

### Vincoli sui record configurabili

Per le misure scegliere colonne di dominio tipizzate per quantità, conteggio, istante, stato o riferimento. Una configurazione JSON versionata può descrivere opzioni e presentazione. Un valore arbitrario privo di tipo non è una fonte numerica per l’aggregatore. Se il futuro strumento mantiene un documento per l’intera Scheda, la versione è immutabile e il lettore convalida i singoli campi referenziati. Valutare normalizzazione dei campi ripetibili se correzioni concorrenti, indici o cancellazione selettiva lo richiedono.

Righe ripetibili identificate da UUID stabile per esecuzione. Identità della riga del modello separata da quella del dato compilato. Per una checklist l’unicità di stato corrente riguarda esecuzione e riga, con revisione verificata. Per un contatore separare serie, ciclo e posizione. Per un movimento distinguere identificatore dell’operazione e gamba. Per le relazioni molti-a-molti usare coppie canoniche quando simmetriche, proibire autoriferimenti. Verificare appartenenza a U anche quando l’identità nativa appartiene a un altro schema.

### Associazione e dissociazione

Per A = B e B = C verificare la coerenza di tutta la componente prima di affermare che A, B e C siano lo stesso episodio. Se esiste già una decisione A distinto da C, fermare la fusione e mostrare il conflitto a chi può risolverlo. Non confondere «deriva da», «fa parte di», «è la stessa esecuzione» e «si riferisce a». Solo l’equivalenza convalidata partecipa alla chiusura transitiva. In caso di separazione ricostruire la componente dalle relazioni residue. Rimuovere un arco non garantisce che non esista un altro cammino. Ricalcolare le finestre vecchie e nuove, preservando la storia lecita della decisione.

## 4. Scrittura e propagazione

**Percorso sincrono.** Il proprietario verifica diritti, richiesta e versione, registra lo stato e avanza la revisione nella stessa transazione. La risposta indica l’identità e l’esito minimo. Una lettura successiva usa la nuova base o dichiara che la proiezione non è ancora aggiornata. Non effettuare chiamate di rete durante la transazione.

**Percorso differito, se necessario.** Scrivere nello stesso commit una voce di invalidazione minimale. Il consumatore acquisisce lavoro con generazione verificata, rilegge la versione ammessa e registra risultato più avanzamento in modo atomico. Se la conferma di consegna si perde, la ripetizione trova il risultato già applicato. Vietato produrre una nuova mutazione nativa durante questa riconciliazione.

| Evento | Reazione |
|---|---|
| Retry della stessa richiesta | Confrontare impronta e restituire ricevuta minima. Stessa chiave con altro intento produce conflitto |
| Stessa consegna ricevuta due volte | Un solo aggiornamento della vista. Nessuna seconda ipotesi o nuova spesa di inferenza |
| Versione inferiore alla nota | Non regressione. Una segnalazione di ritiro richiede comunque riconciliazione con il proprietario e i controlli correnti |
| Due payload per la stessa versione | Isolare l’aggregato, rileggere, segnalare conflitto. Non usare l’ultimo arrivo |
| Sequenza discontinua | Per cursori opachi non inferire buchi dalla distanza numerica. Usare il contratto di copertura del produttore. Se incompleta, ricostruire |
| Spostamento di episodio da domenica a lunedì | Invalidare entrambi i giorni, entrambe le settimane e gli aggregati dipendenti prima di pubblicare |
| Cambia soltanto una pausa o una prova | Invalidare tempo attivo o valutazione anche se collocazione, titolo e durata prevista restano uguali |
| Revoca mentre il worker elabora | Controllo di generazione e permesso al deposito. Rifiutare il risultato superato anche se il valore non è cambiato |
| Eliminazione senza valore leggibile | Segnale minimo del proprietario e indice inverso. Se la vecchia finestra non è determinabile, invalidare la partizione più ampia. Non recuperare contenuto cancellato per individuarla |

Una notifica accorpata basta per una vista di stato corrente se il proprietario può ricostruire l’effetto netto. Per movimenti e transizioni il proprietario deve conservare l’elenco autorizzato degli eventi necessari o un saldo attestato con base e copertura. Un solo snapshot finale non ricostruisce le cause.

## 5. Rilettura coerente e recupero

Nel [lettore AI](../../../workstreams/44-implementation-plan/registro.md#fonti-identita) il controllo della coppia definizione e interprete si applica ai dati interpretati. I fatti nativi rimangono separati. Alla ripartenza si elaborano solo contributi attualmente autorizzati. Un vecchio record non acquisisce un nuovo significato perché è stato riconsegnato in una pagina recente.

1. Aprire una generazione di lavoro separata dalla vista pubblicata. Acquisire per ogni fonte un confine verificabile e il riferimento alla politica corrente. Una versione solo per oggetto non dimostra l’assenza di oggetti aggiunti alla pagina successiva.
2. Scorrere le pagine sullo stesso insieme ordinato, con cursore opaco legato a persona, filtro e revisione. Conservare avanzamento provvisorio separato dal cursore completo. Se il produttore non può garantire stabilità, ripartire su nuova base entro budget.
3. Rappresentare anche eliminazioni e uscite dal perimetro. Rigiocare le variazioni successive al punto di partenza con deduplicazione. Per una finestra di tempo considerare gli estremi pre e post correzione.
4. Rivalidare revisioni, ritiri e autorizzazioni prima della promozione. Usare una sostituzione atomica del riferimento alla generazione pubblicata. Un lavoratore superato non può promuovere la sua generazione.
5. Con cursore scaduto ripartire dalle sole fonti ammesse. Se manca un’autorità indipendente per i ritiri dopo ripristino, applicare K12. Non convertire il reset tecnico della vista in rimozione dell’originale.

Per aggregati su più proprietari conservare un insieme di revisioni, ad esempio agenda a t8, misure a m5, policy a p3. Le revisioni non sono confrontabili fra loro. Se la decisione richiede una fotografia congiunta, verificare la base completa sul confine transazionale previsto o rifiutare la decisione. Una ripetizione illimitata sotto aggiornamenti continui non costituisce una garanzia.

## 6. Esempio verificabile · evoluzione del totale di corsa

Le [prove della sequenza](../../../workstreams/44-implementation-plan/registro.md#campi-tempo) distinguono il ritiro per uno scopo dalla cancellazione nativa. Nel primo caso il record continua a esistere per gli usi ammessi dal proprietario. Per il recupero di una proiezione differita confrontare il taglio del lavoro con quello indipendente prima di accedere alla copia restaurata.

| Passo | Mutazione autorevole | Stato del totale per il periodo |
|---|---|---|
| 1 | Target 3 km, nessun risultato | Nessuna misura registrata. Non affermare che la persona abbia corso zero |
| 2 | Risultato O1, stato S1, 3.500 m | 1 episodio, 3.500 m |
| 3 | Due viste collegate e chat che cita O1 | Sempre 1 episodio, 3.500 m |
| 4 | Rettifica O2, stato S2 sostitutivo, 3.200 m | Sempre 1 episodio, 3.200 m. S1 non contribuisce alla vista corrente |
| 5 | Vecchia notifica S1 dopo S2 | Invariato dopo riconciliazione |
| 6 | Seconda uscita distinta, 3.200 m | 2 episodi, 6.400 m |
| 7 | Terza voce libera di 3.200 m con sovrapposizione incerta | 6.400 m confermati e una voce da chiarire. Nessun totale globale dichiarato completo |
| 8 | Persona collega la terza voce alla seconda | 2 episodi, 6.400 m. Restano tracciabili le due fonti del secondo |
| 9 | Scollegamento di una vista secondaria | 6.400 m se restano autorizzati gli stessi episodi |
| 10 | Ritiro della prima misura senza alternativa ammessa, target conservato | 1 episodio misurato, 3.200 m. La prima misura è esclusa anche dal confronto con il target |

## 7. Costi e criterio per introdurre le proiezioni

Un campione ogni minuto per 365 giorni comporta 525.600 righe per serie, prima di revisioni e copie. Con dieci serie si arriva a 5.256.000 righe in un anno. È un limite di studio per un eventuale uso intensivo, non una previsione di traffico. Una checklist domestica non richiede automaticamente la stessa infrastruttura.

Misurare lettura nativa, vista per giorno e vista per periodo a parità di verità. Per un totale additivo ricostruire solo i periodi toccati. Per una correzione di contatore includere il predecessore e il successore rilevanti. Per un rapporto mantenere numeratore e denominatore. Per una mediana non calcolare la mediana delle mediane come risultato esatto. Per righe filtrate non utilizzare una vista più ampia se rivela un aggregato vietato.

Prima proposta di indici da validare — prefisso titolare e serie con tempo e identità stabile, identità di episodio e slot, dipendenza inversa per revisione materiale, chiave univoca di consegna per consumatore e generazione. Verificare prima gli indici esistenti. Misurare costo di scrittura, attesa lock, dimensione e tempi di ritiro, oltre alla latenza. Nessuna nuova infrastruttura distribuita finché non emerge un limite riproducibile.
