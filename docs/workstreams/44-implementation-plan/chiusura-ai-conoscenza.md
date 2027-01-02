# 44 · Completamento congiunto di Chat AI e conoscenza personale

[Registro e fronte attivo](registro.md#completamento) · [Componenti](componenti.md) · [42/43](../../architecture/ai/README.md) · [45–47](../../architecture/personal-knowledge/README.md) · [Perimetro D1–D5](../../architecture/personal-knowledge/47-personal-knowledge-integration/03-consegna.md#perimetro-operativo) · [Verifiche](verifiche.md)

Questa pagina è parte del 44. Ordina il lavoro fra i due domini e fornisce criteri di uscita. Il [registro](registro.md) resta l’unica sede degli stati esecutivi. Non ripartire dall’audit storico B00, non trattare B14 come prova globale e non sostituire i contratti integrali con questa guida.

<a id="ripresa"></a>

## 1. Ripresa sul ramo effettivo

1. Sul ramo `codex/phase-2-ai` verificare HEAD locale e remoto, stato e differenze del worktree, aggiornamenti concorrenti, istruzioni di AGENTS e [standard di test](../../development/testing-standard.md). Preservare il lavoro di altre sessioni. Confrontare con [b57e99bcf](https://github.com/MattiaRubino/dante/commit/b57e99bcfcb4c7b7d8fe1b164e5723d43a28f6a8) per individuare eventuali implementazioni successive. Non importare di nuovo il ramo di ricerca.
2. Leggere il [fronte H09](registro.md#memoria-h09), le righe [C09/AC09](registro.md#h09), il [passaggio con H08](registro.md#ponte-memoria), il [raccordo delle responsabilità](../../architecture/personal-knowledge/47-personal-knowledge-integration/07-revisione.md) e le relative specifiche. H09 si chiude insieme ai suoi produttori e consumatori. Mantenere anche tutte le righe aperte degli altri profili.
3. Per ogni incremento registrare **prima** la differenza osservabile sul candidato e l’asserzione che la rileva. Se il comportamento esiste, provare e riusare il percorso attuale. Se manca, intervenire sul titolare. Se è condizionato, registrare condizione, parte realizzabile e primo impedimento. Un rinvio circoscritto non blocca le altre righe.
4. Dopo ogni incremento aggiornare nel 44 le sole righe toccate, indicando requisito e caso, file e nome della prova, ambiente e sostituti, revisione, comando, risultato, primo residuo e condizione di ripresa. Per gli ID K e PK usare riferimenti nella medesima evidenza del caso AI collegato, oppure una voce dedicata nel registro quando manca un equivalente. Non creare un secondo stato per lo stesso lavoro.

<a id="controllo-della-base-documentale"></a>

### Base storica precedente a D1

Per lo stato corrente leggere il [censimento congiunto](registro.md#completamento). Il [ricalcolo](#ricalcolo) comprende anche le righe riaperte e i contratti K e scenari PK.

Al riferimento sopra, il conteggio delle righe operative del registro dà il quadro seguente. È una fotografia delle evidenze registrate, da ricalcolare alla ripresa. Le percentuali storiche nel registro riguardano altre revisioni.

| Identificativi | Totale | VERIFIED | IMPLEMENTED | IN PROGRESS | TODO |
|---|---:|---:|---:|---:|---:|
| C | 180 | 6 | 0 | 156 | 18 |
| AC | 484 | 220 | 0 | 131 | 133 |
| V | 50 | 14 | 0 | 32 | 4 |
| A–I | 9 | 0 | 2 | 7 | 0 |
| Totale | 723 | 240 | 2 | 326 | 155 |

I 48 contratti K e i 135 casi PK ampliano la copertura da dimostrare. Le specifiche comuni C09 mantenute nel 46 hanno gli stessi ID del 43. Nessun doppio conteggio, nessun credito automatico per corrispondenza tematica. Per H09 risultano 17 contratti in corso anche se 46 dei 52 casi AC09 hanno un riscontro nel proprio perimetro.

<a id="primo-incremento"></a>

<a id="d1"></a>

## 2. Tappa 1 · conservare il dato dopo la cancellazione della chat

**Consultazione del profilo.** Per K39–42 vale la [decisione sulla ricerca singola](registro.md#ricerca-profilo). Filtri e selezione multipla sono rinviati. Mantenere visibili nel registro anche le prove non eseguibili finché resta il rinvio.

**Lettura dei totali.** Mostrare anche il perimetro operativo al netto delle due prove legate alle funzionalità rinviate del Profilo, PK112 per il filtro di stato e PK115 per la selezione multipla. Continuare a provare la parte di PK112 sulla validità del cursore. Mantenere sempre il conteggio integrale e distinguere i requisiti della tappa 1 da quelli assegnati alle tappe 3 e 4.

**Riesame della tappa 1.** Consultare il [riesame dei percorsi effettivi](registro.md#riesame-regia) e le [prove di delega per lingua e profilo](registro.md#regia-profili). Separare le prove dei tre collegamenti dalla copertura del linguaggio libero e dalle altre famiglie di conoscenza. Riprendere dalle [prove D1 sugli orari](registro.md#prove-orari-autonomi), dalle [sessioni](registro.md#sessione-reale) e dal [permesso D5](registro.md#permesso-d5). Preservare i risultati già osservati ed estendere le verifiche alle altre famiglie applicabili. [D1](../../architecture/personal-knowledge/45-personal-knowledge-hld/02-decisioni.md#d1) è approvata. Attuare il [contratto di persistenza e migrazione](../../architecture/personal-knowledge/46-personal-knowledge-lld/02-postgresql.md#d1) con i [casi di accettazione](../../architecture/personal-knowledge/46-personal-knowledge-lld/03-accettazione.md#d1). Alla base della tabella precedente la semantica era diversa. Per il nuovo requisito il registro riapre AC09-05 e AC09-45. Il conteggio storico non è trasferibile.

1. Seguire [Home](../../../apps/backend/src/dante/modules/chat/history.py) → [Memory](../../../apps/backend/src/dante/modules/memory/owner.py) → [conversione dei puntatori v4](../../../apps/backend/src/dante/modules/memory/declarations.py) e [orari personali](../../../apps/backend/src/dante/modules/memory/habit_store.py), lettori e [profilo](../../frontend/app-shell/memory.md). Cercare tutti gli usi di register_declaration, retract_last_declaration, withdraw_chat e forget_chat. Il produttore possiede la voce. La chat resta una provenienza facoltativa dopo il salvataggio.
2. Riprendere in [test_personal_memory.py](../../../apps/backend/tests/integration/database/test_personal_memory.py) i casi `test_saved_habits_survive_chat_isolation_and_source_withdrawal` e `test_personal_time_correction_and_erasure_without_origin`. Controllare separatamente il testo di una vecchia risposta e il valore ottenuto con una nuova domanda. L’assenza di «12» non dimostra la presenza di «13». Conservare le garanzie di ritiro della fonte, esclusioni, rettifica, blocco e isolamento. Applicare la procedura del repository per i test superati dal nuovo requisito.
3. Provare «in ufficio pranzo alle 12», correzione a 13, eliminazione della conversazione, nuova chat e lettura dal profilo anche senza modello. Entrambi leggono 13 senza testo originario. Dopo oblio della voce nessuna ora. Invertire l’ordine ed eseguire anche senza correzione. Dimostrare l’esito di competizione tra salvataggio e ritiro, la ripresa da copia e la migrazione di un proprietario senza recupero retroattivo.
4. Per nome, appellativo e altezza seguire Account e distinguere dato già salvato, ingresso effettivamente supportato e conflitto con dati esistenti. Non dichiarare disponibile un riconoscitore generale per analogia. La [decisione D5](../../architecture/personal-knowledge/47-personal-knowledge-integration/03-consegna.md#d5) richiede il percorso protetto F08. Provare le varianti positive con dati sintetici e qualificare separatamente l’apertura reale. Controllare A, D, V11, C09-03/04/10/13/14/16/17, AC09-05/45 e i casi PK collegati prima di aggiornare gli esiti.

### Raccordo tra le tappe 1 e 2 · una sessione reale

Ripartire dalle [prove della sessione](registro.md#sessione-reale), delle [serie](registro.md#serie-native) e del [consuntivo](registro.md#consuntivo-routine). Verificare le combinazioni residue sul candidato corrente.

Riprendere C09-01–04 e 09–12 con un caso che attraversa Home e Temporal. Usare [47.4 §4](../../architecture/personal-knowledge/47-personal-knowledge-integration/04-guida-codex.md), [47.5 §3](../../architecture/personal-knowledge/47-personal-knowledge-integration/05-guida-integrata.md) e [K43–48](../../architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md). Il risultato minimo è una domanda precisa su una singola attività registrata. Questo percorso non dipende dalla creazione di nuovi strumenti o dal completamento delle ricorrenze in chat.

| Passo | Cosa deve osservare la prova |
|---|---|
| Acquisizione | A e B sono attività omonime della persona. C appartiene a un altro account. Senza riferimento univoco Home chiarisce solo fra A e B. Con selezione verificata di A legge soltanto lo scopo richiesto |
| Calcolo | S su A dura 45 minuti, pausa di 10. Un impegno soltanto previsto non aggiunge tempo. Risposta locale di 35 minuti con periodo e natura della misura, senza richiesta al modello |
| Indipendenza | Racconto, doppia vista e sintesi della stessa S non aggiungono minuti né diventano una preferenza. Una vista sintetica prova soltanto il contratto di ingresso. Vedi [PK120–122](registro.md#ingressi-durata) per il confronto fra fonti, il rifiuto circoscritto e la rettifica manuale |
| Correzione | Modificare la pausa a 5 nel produttore. Una nuova chat, anche isolata dalle sintesi, può leggere 40 tramite riferimento autorizzato. «Quella» senza riferimento richiede chiarimento. Una risposta tardiva da 35 non torna corrente |
| Ritiro | Ritirare la chat conserva S. Ritirare S invalida le proiezioni dipendenti. Nessuna riapparizione da indice o cache. Una fonte indisponibile non prova tempo nullo |
| Rischio di estensione | Con 60 minuti dichiarati sull’intera settimana e copertura parziale, distinguere 40 registrati da 60 riferiti. Non produrre 100 né introdurre una sessione mancante |

Ispezionare [chat/facts.py](../../../apps/backend/src/dante/modules/chat/facts.py), [temporal/recorded_total.py](../../../apps/backend/src/dante/modules/temporal/recorded_total.py) e [temporal/recording_evidence.py](../../../apps/backend/src/dante/modules/temporal/recording_evidence.py). Il primo percorso aggrega per mese. Il lettore per riferimenti è un punto di riuso per attività, con i limiti di [47.7](../../architecture/personal-knowledge/47-personal-knowledge-integration/07-revisione.md). Prima di produrre un totale per serie, dimostrare come chiudere l’insieme delle occorrenze incluse. Per la sola durata attiva di una persona usare l’unione degli intervalli pertinenti. Non trasferire al modello il compito di sommare le sessioni.

<a id="sequenza"></a>

<a id="tappe"></a>

<a id="3-proseguire-fino-alla-chiusura-del-perimetro-applicabile"></a>

## 3. Cinque tappe per completare il perimetro applicabile

[Stati e quantità per tappa](registro.md#completamento) · [Contratti K](registro.md#contratti-k) · [Scenari PK](registro.md#scenari-pk) · [Controllo dei totali](#ricalcolo)

Ogni riga ha una sola tappa principale per il conteggio. C e AC seguono il profilo nella prima colonna, V la propria origine AC, K e PK la tappa esplicita nel registro. I nove percorsi A–I vengono riesaminati a ogni consegna che li tocca e contati nella quinta. Le dipendenze si anticipano quando servono. In particolare la prima tappa usa già H10, H15–16, H19–20 e H24 per il controllo delle letture, della sessione, dei diritti, della consegna e della ripresa.

| Tappa e profili principali | Lavoro osservabile | Condizioni di uscita e controlli trasversali |
| --- | --- | --- |
| 1 · Chat, profilo e autorizzazioni · H05–09 | Completare D1 e D5 nei percorsi ammessi di Home e Profilo. Controllare ricezione, lingua, vincoli e autorità per parte. Verificare una sessione reale. Per le dichiarazioni personali chiare verificare [adozione e rettifica nel primo turno](registro.md#memoria-discreta), senza avvisi o secondo assenso. Cambiare l’oggetto o un qualificatore prima della scrittura e, dove prevista, della conferma. Ripetere dopo risposta persa. Unificare ammissione, gestione, regole datate, letture e ritiro nel proprietario competente. | C09-01–08, 10, 13–17, K01–05, 07, 09, 11, 39–44. Una sola ricevuta valida. Escludere effetti da testo riportato e preferenze ricavate da comandi di calendario. Provare isolamento, correzione senza chat, sospensione e cancellazione, cambio di generazione durante un lavoro e riapertura. Controllare i divieti prima di ricerca, calcolo, invio e pubblicazione. A/B/D/G/H. |
| 2 · Agenda, sessioni e letture · H10, H15–16 | Estendere la lettura a serie, sottosessioni e risultati. Separatamente estendere il comando di ricorrenza per termine civile con le stesse regole native dell’agenda e la conferma della serie. Dimostrare letture alla data richiesta, ricerca per scopo, mandato e ripetizione del comando. | K17, 31–34, 45–48, PK123–135. Distinguere conteggio, data finale e durata della singola seduta. Verificare anniversari, fusi, omonimi, pagine, rettifiche, eccezioni e consegna differita. Nessun frazionamento per aggirare il parser, nessuna ripianificazione implicita. B/D/E. |
| 3 · Fonti, apprendimento e proposte · H11–14 | Completare C09-09–12 su basi miste. Comporre ingressi, schemi versionati e identità riconciliate. Separare pratica, esito di obiettivo, deduzione da scelte libere, adozione e adattamento. Controllare stime, piani e iniziativa proattiva dopo correzione, divieto o perdita di prova. | K06, 13–22, 23–30, 35–38. Un orario imposto non produce un voto. Una preferenza nuova lascia invariata la serie accettata. Impedire che una proposta rientri tra le proprie prove. Confrontare alternative a parità di informazioni e verificare la separazione fra proposte, avvisi richiesti e risposte. C/D/E. |
| 4 · Sicurezza, esecuzione e ripristino · H17–24 | Collegare controllo del destinatario, autorizzazione al modello, costo, quota, capacità, ripresa e diagnostica. Provare perdita di risposta, concorrenza, arresto, eventi fuori ordine e ricostruzione dopo revoca. | K08, 10, 12, 21–22. Riconciliare un esito incerto prima del nuovo invio. Impedire la riapertura su una versione anteriore a un ritiro non riconciliato. Distinguere infrastruttura locale, simulazione ed esercizio. B/C/F/G/H. |
| 5 · Revisione integrata e consegna · H01–04, H25–26 | Ricomporre [requisiti](registro.md#requisiti), [famiglie](registro.md#famiglie), [componenti](registro.md#componenti), [profili](registro.md#profili), [varianti](registro.md#varianti), [percorsi](registro.md#percorsi), K e PK sulla stessa base. Rivedere percorsi raggiungibili, compatibilità, migrazioni, regressioni e ritorno alla versione precedente. | K38 e riesame di F01–F10 e A–I. Distinguere evidenze riproducibili, simulazioni, limiti di misurazione, esclusioni e residui. Preparare il candidato e fermarsi prima della validazione globale B14. Dopo il via esplicito seguire la [consegna](#uscita). Nessun rilascio o merge automatico. |

### Controllo a ogni incremento

Per la tappa 1 conservare la base dei [sei gruppi](registro.md#sei-incrementi) e usare il [riesame dei residui](registro.md#riesame-tappa-uno) per le priorità. Aggiornare la tabella del riesame insieme alle righe di origine a ogni cambio di stato. La verifica di un caso non qualifica automaticamente il contratto complessivo.

Per le [modifiche di agenda](registro.md#effetti-agenda) confrontare conferma, ripetizione della richiesta e consultazione dell’esito. Controllare separatamente il gruppo atomico, la proposta settimanale con movimento di una sola occorrenza e le conseguenze personali indipendenti. La copertura del catalogo Temporal non qualifica da sola gli altri produttori.

Per il [bilancio fra titolari](registro.md#bilancio-parti) alternare ordine e lingua delle clausole, serie e attività, gesto distinto e ritentativo. Corrompere il risultato anche dopo la scrittura, quindi rileggere da un’altra transazione. Confrontare prima lettura, termini iniziali e stato corrente dopo cambio del termine o stop. Ripetere sul percorso locale e su quello mascherato, mantenendo distinte le prove di interpretazione da quelle di adozione. Per una proposta nuova verificare anche la revisione del bersaglio durante la pausa delle preferenze e il rifiuto di riscontri che appartengono ad altre domande.

Il [secondo gruppo](registro.md#regia-operazioni) separa l’aggiornamento del totale visibile in Home dalla prova interna di una proposta dipendente. Per verificare AC06-12 in Home occorre una proposta ammessa nella conversazione e la prova della sua consegna dopo la correzione.

Per la [proposta sul residuo mensile](registro.md#residuo-mese) usare il totale personale e solo le fasce richieste. Ottenere separatamente il sì al recupero nel mese corrente e il sì a dividere il residuo fra gli intervalli mostrati. Ripetere dopo una variazione del tempo già registrato e una revoca prima della consegna. L’agenda resta intatta.

Il [terzo gruppo](registro.md#contesto-fonti) segue le fonti fino al rilascio in Home. Il [quarto gruppo](registro.md#ammissione-turno) collega l’ammissione della chat alla verifica del proprietario. Il [quinto gruppo](registro.md#regole-civili) verifica scadenze, elenchi e ritiro dei collegamenti in Profilo e chat. Il [sesto gruppo](registro.md#recupero-personale) verifica recupero locale, transizione dei dati ed epoche del canale. Il prossimo confronto riguarda il catalogo degli effetti e il bilancio delle singole parti del turno. Conservare D1, D5 e i rinvii decisi. Per i residui usare le singole righe del registro.

Applicare il [controllo delle regole oltre gli esempi](verifiche.md#generalita) anche alle righe già verificate e riportare i [limiti trasversali](registro.md#generalita).

1. **Prima** fissare revisione, perimetro, effetti attesi e vietati. Partire dalle righe della tappa e includere i produttori e i consumatori toccati anche se assegnati altrove. Le chiavi nella colonna di uscita indicano incroci da riesaminare. Per l’elenco integrale valgono tutte le righe assegnate nel registro.
2. **Durante** verificare il caso ammesso, quello negato e, quando applicabile, il cambio di condizioni fra richiesta e consegna e la ripetizione dopo risposta persa. Eseguire prove mirate e regressioni dei percorsi dipendenti secondo lo standard. Registrare ambiente, dati, comando, esito, esclusioni e revisione. Riaprire le verifiche invalidate nelle tappe precedenti.
3. **Nella stessa modifica** allineare le fonti interessate. Decisioni e responsabilità nel 42/45, contratti e varianti nel 43/46, raccordi e condizioni nel 47, procedure ed evidenze nel 44. Aggiornare dove coinvolti Dominio, Dictionary, migrazioni, specifica API e client generato, interfaccia, registro dei test, mappa e handoff. Se cambia una decisione correggere i riferimenti attivi e conservare la portata storica delle prove. Chiedere prima di introdurre comportamenti di prodotto non approvati.
4. **Alla consegna** confrontare il conteggio prima e dopo per Chat AI, conoscenza personale e insieme. Esplicitare ID chiusi, riaperti, aggiunti, impedimenti, lavoro indipendente e prima prova successiva. Controllare anche le dimensioni trasversali AI-REQ, famiglie, G, H, F01–F10 e decisioni D1–D5. Non sommarle agli ID già censiti. C09/AC09 comuni valgono una volta. Richiami e varianti interne a un ID sono condizioni cumulative.
5. **Per chiudere** occorrono evidenze per tutte le righe applicabili e per le dipendenze riesaminate. Se una parte è rinviata, mantenere ID, decisione, motivo, condizione di rientro e residuo visibili. Procedere sui lavori indipendenti lasciando aperta la tappa interessata. Dichiarare separatamente completamento del perimetro approvato e validazione globale. Un requisito ancora applicabile senza prova impedisce di dichiarare il 100%.

L’ordine governa le dipendenze. I rischi di accesso, perdita di dati, doppio effetto o ripristino di un divieto si correggono appena emergono. Valgono sempre [il controllo dei cicli](cicli-automazioni.md) e le garanzie dell’intero 42/43.

Per [PK123](registro.md#ambiti-personali) distinguere il bersaglio Activity da Routine ed Evento ricorrente. Perdere la risposta dopo la scrittura della serie e il recupero personale. Mantenere separati i riferimenti delle due parti. Per K45 verificare anche la disponibilità effettiva dei consumatori, distinguendo proposte con valori liberi, spostamento e cambio di durata. Non trasferire una preferenza attraverso il titolo.

Per le [serie esistenti](registro.md#serie-esistenti) ripetere dichiarazione, scelta fra omonimi e rettifica dopo la creazione, anche quando il primo salvataggio personale è fallito. Verificare a parte la ricerca di un intervallo per una sessione aggiuntiva. L’orario proposto in chat richiede copertura completa e non genera alcuna prenotazione. Conservare aperto K45 fino alla verifica di tutti gli altri scambi previsti da 46.15.

Per [misure e prove](registro.md#misure-e-prove) ripetere la lettura mensile anche con sovrapposizioni fra attività, ora ripetuta, correzione, ritiro e cronologia. Per PK34–46/54/58/60/69/74–78 separare ingressi nativi, verifiche dei contratti e strumenti futuri. Ripetere i calcoli dopo riordino, riconsegna e ritiro dei permessi. Verificare il perimetro di ciascuna riga nel registro.

Per [fonti, identità e rettifiche](registro.md#fonti-identita) verificare i titoli equivalenti e quelli distinti in lettura, proposta, scrittura e ricerca. Confrontare la conferma in due conversazioni e il reinvio dello stesso comando. Per PK41/42/44/59/62/67/80–89 distinguere dati PostgreSQL e contratti sintetici. Verificare conflitti anche transitivi e a consegna invertita. Non dedurre dalla proiezione la disponibilità di un archivio di riconciliazioni.

Per [campi, storia e dipendenze](registro.md#campi-tempo) ripetere le prove su identità di campo, intervalli, perdita delle prove, recupero e ritorno al produttore. Per PK05/47/48 distinguere la proposta linguistica simulata dall’ammissione reale Home, dalla conferma della fonte e dalla chiamata esterna su una preferenza F05. Per le varianti obbligatorie D1 e D5 di PK24/28/32 usare anche la verifica successiva. Per K22 rieseguire anche le prove sul budget e sul pannello nativo.

Per la [rilettura personale](registro.md#rilettura-personale) contare le letture delle origini e della raccolta protetta. Verificare anche la consegna da un secondo dispositivo e la perdita di una prova senza cambio di consenso. Confrontare copie precedenti e successive alla revoca a parità di generazione ordinaria. In PK86/89 usare due transazioni e un indice ricostruibile nel database di prova. Rimangono distinti l’attivazione F08, il comando di riconciliazione nativo e la custodia indipendente del manifesto.

Per le [versioni personali](registro.md#versioni-personali) ripetere su due sessioni la correzione, la perdita della risposta, la rimozione della chat e il comando tardivo. Per PK09 controllare attività, routine, evento ricorrente e omonimie. Per PK25/27/28/29/32 contare separatamente tentativi, risposte ed effetti, confrontare gli account e la sola copia precedente con autorità mancante, revocata e disponibile. Per K06/18/23–26/31/33/34 confrontare le prove dei produttori simulati con il comportamento delle famiglie native già esposte. Tenere separati tempi dei calcoli, tempo del database e latenza percepita.

Per [parti e fonti](registro.md#parti-e-fonti) rieseguire la richiesta autonoma nei due ordini con ramo e permessi validi, sospesi e superati. Ripetere con frase dipendente e senza giorno. Verificare su PostgreSQL il ritiro durante la lettura e confrontare il tempo di calendario con quello della sessione. Incrociare due decorrenze alla stessa ora civile, approssimazione dell’identità, correzione del totale e revoca delle componenti. Per K02/04/43/44 la prossima prova deve seguire la stessa informazione fino ai destinatari, compresi quelli esclusi, senza aprire il canale sanitario reale.

Per [fonti e usi](registro.md#fonti-e-usi) mantenere il primo lettore aperto fra due operazioni di una seconda sessione, senza espellere il profilo dalla prima. Confrontare il risultato del giorno e quello al singolo istante. Alternare correzione, pausa, ripresa e ritiro. Abbinare fascia preferita e divieto sulla stessa fascia. Verificare anche i campi caricati prima del risultato nella rettifica, nella proposta e nella deduzione. Sul produttore simulato cambiare finalità e versione lasciando invariato il resto. Prima di chiudere K44 seguire ogni destinazione fino alla consegna e al ritiro.

Per la [lingua dei prompt](registro.md#lingua-prompt) seguire [H18](../../architecture/ai/42-high-level-design/18-modelli.md#lingua-modelli) in ogni nuova integrazione. Confrontare struttura, ruoli e citazioni in italiano e inglese. Verificare anche la risposta esplicita nella lingua opposta, l’uso della lingua della richiesta con UI diversa e il recupero del messaggio dopo una consegna interrotta. A ogni revisione ricontrollare le identità delle composizioni e le ricevute. Le impronte precedenti di `DANTE_UAT_INTERPRETATION_ROUTES` non abilitano i nuovi interpreti. Abilitare in prova solo l’impronta autorizzata per quella coppia di lingua e profilo. Tenere separati esiti simulati, richieste sintetiche reali e qualifica di rilascio.

Per le [relazioni fra preferenze](registro.md#regia-eccezioni) confrontare richiesta nativa in una seconda conversazione e richiesta mascherata, prima e dopo ritiro della fonte. Variare lingua, ordine delle dimensioni, durata e dicitura della direttiva. Invertire il legame, separare validità e fascia, rimuovere o trasferire la direttiva. Verificare che il selettore del dialogo non partecipi all’interpretazione della busta. Controllare ancora dimensioni, contenuto, assenza di cronologia e di strumenti. Al cambio di composizione rieseguire la verifica dei riferimenti ritirati.

Per la [validità per dimensione](registro.md#regia-validita) variare una dimensione alla volta e poi entrambe. Verificare che un termine scomparso, una decorrenza illegittima o un’aggiunta nel titolo non diventino una preferenza permanente. Provare la singola settimana e l’inizio futuro su Home con due sessioni, ripetizione del comando e cancellazione della chat. Ripetere il percorso nativo fino alla scadenza civile e con il comando di agenda nei due ordini, inclusa la rinuncia alla modifica del calendario.

Per l’[interpretazione personale](registro.md#regia-significato) variare ordine, lingua, soggetto, azione, orario, ricorrenza e luogo. Confrontare correzioni nello stesso messaggio e sostituzioni settimanali, verificando valore risultante, mancato invio delle parti private, persistenza, ripetizione del comando e D1. Per più rettifiche variare indipendentemente ordine dei valori e ordine dei legami. Provare omissione, sovrapposizione e destinazione errata. Ripetere insieme a orari personali e a una proposta in agenda. Mantenere separati i profili qualificati per prova e i percorsi effettivamente abilitati.

Per le [misure in Home](registro.md#misure-home) distinguere l’estrazione, il confronto di sola lettura e l’eventuale decisione sull’identità dell’episodio. Verificare che un totale parziale non diventi un totale unico e che una traduzione non aggiunga osservazioni.

Nella prova della domanda sul totale passare da service.admit. Permutare le tre parti della richiesta e confrontare una precisazione nello stesso turno con la risposta immediata. Variare il valore dichiarato indipendentemente dal totale registrato e verificare anche la discordanza di giorno o unità. Variare titolo, data, lingua, unità, stato della registrazione e numero di obiettivi compatibili. Controllare il reinvio della stessa richiesta. Verificare il passaggio da service.admit a history.window sia con relazione espressa subito sia con scelta al turno successivo. Correggere la fonte prima e dopo la scelta, aggiungere un secondo obiettivo e spostare la risposta in cronologia. Controllare anche il ritiro della sessione su una connessione indipendente fra inventario e risposta. Non estendere l’esito a richieste senza voce o giorno verificabili.

Mantenere fissi quantità e obiettivo mentre si varia il significato dichiarato. Verificare anche lettura inferiore, posizione nulla, dubbio sul tipo, rapporto e incompatibilità con la somma. Provare la richiesta senza bersaglio dopo confronto esplicito e dopo chiarimento, includendo rettifica della fonte, unità diversa e data incompatibile. Per la ripresa verificare la quota nativa indipendentemente dal risultato mostrato prima.

Per il [profilo di disponibilità](registro.md#regia-significato) verificare il contratto di forma C07-02 separatamente dalla semantica C07-03. Variare ordine e presenza dei vincoli, ripetere i divieti, ritirare il solo avviso. Allineare l’orologio di pubblicazione a quello delle osservazioni. Provare sia la finestra libera sia l’agenda occupata, distinguendo la lettura ignota da ciascuna. Una sola proposta ammessa non costituisce conferma del monitoraggio.

Per il [vincolo della risposta](registro.md#regia-risposta) sostituire la fonte mantenendo invariati i segnaposto esposti. Provare anche un cambio dei limiti durante il trasporto, una risposta contraddittoria, il rifiuto, il troncamento e la perdita della risposta. Confrontare gli effetti e il numero di tentativi dopo due ripetizioni, distinguendo consumo noto e riserva. Per AC07-09 presentare gli stessi contenuti con origine esterna o mista al confine interno del motore. L’importazione documentale resta rinviata.

Per le [alternative di consegna](registro.md#regia-modalita) confrontare richiesta nativa e interpretazione mascherata, con e senza presupposto di assenza. Incrociare servizio disponibile o indisponibile, risultato incompleto, finestra presente o assente, ordine inverso e ritiro. Controllare sull’esito recuperato anche l’assenza di proposta e di attivazione. Per la richiesta risolta provare cambi d’ora, date locali diverse e limite stretto del primo controllo.

Per la [validità settimanale](registro.md#regia-settimana) variare la posizione della settimana rispetto al verbo e ai campi in entrambe le lingue. Verificare che un ordine sulla base resti sulla base. Confrontare i valori effettivi e ordinari dopo il salvataggio e il rientro. Provare anche risposte formalmente valide che spostano oppure omettono la settimana.

Per le [prove di disponibilità](registro.md#regia-ordine) permutare anche le risposte incompatibili che condividono identificatori con altri tentativi. Verificare che un conflitto lasci utilizzabili le letture indipendenti. Ripetere una richiesta a cavallo dei cambi d’ora, controllando istanti e scarti da UTC anche nella risposta riletta dal database.

Per le [dipendenze del turno](registro.md#regia-dipendenze) controllare il verso di ogni relazione, l’indipendenza dall’ordine dei collegamenti, i cicli prima e dopo il raggruppamento e la raggiungibilità del lavoro indipendente. Per le scelte da una lista verificare l’identità della vista anche quando l’ora di scadenza ricorre due volte.

Per le [garanzie del contesto](registro.md#regia-garanzie) ripetere su dialogo e tre interpreti nelle due lingue il cambio di lingua, identità, permessi, revisione, scadenza e costo a busta invariata. Mutare il singolo ruolo e il singolo ambito nel profilo domanda e avviso. Provare anche un riferimento numerico a una lista con e senza un’altra dichiarazione personale. Verificare assenza di testo nelle tracce, consegna esatta, esito di un risultato orfano seguito da lettura indipendente e singola contabilizzazione alla ripetizione. Una nuova destinazione richiede la propria qualifica.

Per lo [stato dei monitoraggi](registro.md#regia-incarichi) provare sia il primo ingresso sia la ripetizione del giorno dopo. Confrontare lettura singola, pagina, cronologia e ripresa oltre il primo gruppo. Controllare che una revisione intermedia alterata blocchi il recupero e che una notifica aperta durante l’attesa del blocco non rimanga nel contatore. Misurare le interrogazioni a parità di epoca, mantenendo la verifica di visibilità di ogni card. Distinguere le prove sul candidato con PostgreSQL dalla qualifica operativa del ritiro V02.

Per la [ripresa degli incarichi](registro.md#ripresa-incarichi) chiudere il client e riaprire da un’altra conversazione con lo stesso account. Ripetere conferma e lettura dopo la pubblicazione, provando anche lo scambio dei riferimenti. Sul sostituto del connettore interrompere il tentativo prima e dopo la trasmissione. Verificare identità, incertezza, limite delle letture e impossibilità di duplicare il comando.

Provare due alternative entrambe valide e scambiarne l’intervallo alla conferma. In PostgreSQL contare separatamente richiesta, decisione e revisioni della collocazione. In Home incrociare due chat con chiavi uguali e scelte opposte sulla ricevuta. Verificare perdita del collegamento prima e dopo il commit, lettura in ritardo, ripetizione esplicita e consegna dell’eventuale avviso. Distinguere il recupero del comando dalla ripresa del solo seguito. Per il connettore consegnare la rettifica prima del predecessore su pagine diverse e provare anche una catena ambigua. Registrare separatamente simulazione del provider, fotografia PostgreSQL di sola lettura ed eventuali prove su infrastruttura distribuita.

Per [AC16-12/13](registro.md#ripresa-incarichi) lasciare invariata l’interfaccia. Verificare che un destinatario privo di transazione comune non trasformi un vincolo indivisibile in pubblicazione differita. Dal motore richiedere l’avviso al momento della conferma nativa. Incrociare pubblicazione immediata e differita, due conferme, errore di inserimento, perdita del riscontro, autorizzazioni e lettura dopo apertura. Per AC16-16/17 separare i destinatari, ripetere l’errore di formato nelle risposte dirette e alla verifica, poi cambiare generazione durante l’uscita. Rileggere la prova dalla generazione corrente. Conservare le varianti di automazione e annullamento remoto come prove distinte.

Per [AC16-18/19/20](registro.md#ripresa-incarichi) verificare il replay dopo una seconda modifica sui due percorsi, con lettori Home vecchi e nuovi. Usare una copia precedente alla pubblicazione e allo stop, confermare l’apertura sul primario, isolare entrambe le storie e ripetere il confronto dopo riavvio. Tentare la pubblicazione con formato sconosciuto o prova della creazione alterata a presa già ottenuta. Tenere separata V49 per le attestazioni fuori host.

Per [AC15-06/18](registro.md#ripresa-incarichi) togliere la garanzia di assenza di inviti conservando il resto del profilo. Verificare che non siano richiesti approvazione o invio. Confrontare una raccolta leggibile e una modificabile senza protezione complessiva, variando il permesso durante la lettura. Non attivare profili esterni per questa verifica.

Per [AC15-05/13/20 e V39](registro.md#ripresa-incarichi) ripetere le prove con serie omonime, inclusione ed esclusione della data iniziale, registrazioni, salti e modifiche individuali. Confrontare lo stesso piano prima e dopo l’adozione di una preferenza dedotta. Dopo uno spostamento chiedere il ritorno, occupare la fascia prima della domanda o prima della conferma e verificare il ramo attivo, le due ricevute e le altre date. Interrompere il commit del seguito privato e quello dell’ammissione del connettore simulato. Misurare separatamente il numero di chiamate SQL e il numero di effetti persistiti.

Per [C15-01–07](registro.md#autorita-effetti) variare titolare, operatore, sessione, versione, ordine e dipendenze su una sola conseguenza alla volta. Far scadere il primo limite durante la scrittura. Controllare calendario, ricevuta, avviso e stato del controllo dopo il rollback. Sul connettore simulato far concorrere tre richieste uguali, modificare il contenuto a chiave invariata, conservare solo il diritto di consultazione, poi revocarlo. Fra ammissione e invio inserire stop, scadenza, correzione dell’approvazione, semplice osservazione o esito definitivo. Contare le letture con blocco sul giornale per transazione. Una richiesta di ritorno richiede una rilettura distinta e non genera un comando se la fonte non può proteggere la fascia.

Per la [delega privata e il ritorno di pubblicazione](registro.md#quote-delega) eseguire le prove di limite, le transazioni di gruppo e le prove del connettore su PostgreSQL isolato. Confrontare due cardinalità, ripetizione, riserva in sospeso, cambio di giorno, revoca e due ricevute concorrenti. Riavviare il destinatario con una scheda già pubblicata, ripetere l’evento e togliere la visibilità. Misurare incarichi, verifiche e consumi prima e dopo. Per C16-07 e V49 ripetere la diagnosi anche con una copia internamente coerente ma arretrata. Richiedere una prova indipendente fuori host prima di qualificare la riapertura.

Ripetere la [scelta nativa](registro.md#instradamento-nativo) con modello spento e credenziale assente. Controllare nuova vista, residuo di lettura, prerequisito mancante e ripetizione concorrente con un altro identificativo. Per le [sintesi](registro.md#proiezione-revocata) cambiare il permesso e ripristinarlo senza cambiare il testo. Sul [trasporto Home](registro.md#guasto-fornitore) contare anche gli invii visti dalla controparte e confrontarli con tentativi e addebiti dopo la riapertura. Per il [giornale del connettore](registro.md#attesa-riscontro) verificare concorrenza, limiti ridotti, arrivo tardivo e lettori precedenti. Ripetere le prove di infrastruttura prima della qualifica esterna.

Per la [conoscenza personale](registro.md#isolamento-personale) alternare sullo stesso collegamento fisico due account con la stessa richiesta. Includere il rollback e la revoca per uno solo dei titolari. Verificare anche i privilegi effettivi per colonna sul ruolo applicativo e sul ruolo di osservazione.

Per l’[isolamento delle sessioni](registro.md#isolamento-sessioni) variare separatamente account e sessione con comandi pendenti. Controllare vista, trasporto e cache dopo una risposta tardiva. Usare esclusivamente materiale di autenticazione artificiale nelle prove di rifiuto. Verificare assenza dal contesto e dai log, costo del tentativo già concluso e assenza di un secondo invio. Sullo stesso backend PostgreSQL confrontare riferimenti estranei e assenti, privilegi della funzione e separazione delle richieste dopo commit e rollback. Conservare aperti i contratti per le altre superfici e la matrice dei privilegi ancora da verificare.

Per le [spiegazioni autorizzate](registro.md#spiegazioni-autorizzate) verificare il destinatario prima e dopo la lettura, la differenza tra accettazione e visualizzazione e la ricevuta indipendente dopo il ritiro della chat. Ripetere la sostituzione del GIN con una scrittura successiva alla scansione. Mantenere il confronto vettoriale nel laboratorio isolato.

Per i [controlli di esecuzione](registro.md#controlli-esecuzione) separare fine del trasporto, esito del modello e conferma del consumo. Ripetere revoca delle prove e cambio della politica prima e dopo la conclusione. Verificare ogni obbligo e la facoltà di ritorno sul profilo precedente. Distinguere ripartenza senza GPU, generazione reale sul socket, isolamento per esaurimento memoria controllato e qualificazione a carico di produzione.

Per [quote e prove tardive](registro.md#ripresa-quote) ripetere il ritiro prima e dopo l’adozione, invertire i concorrenti e isolare il limite di ciascuna dimensione, inclusa la prima attivazione. Controllare la posizione prima della lettura successiva. Dopo ripristino richiedere [inventario v2](../../architecture/ai/43-low-level-design/24-recupero.md#c24-05) e verifica anche del tentativo già pagato. Separare i processi che consegnano la prova, variare il canale, ripetere la rettifica e togliere autorità prima del commit. Sul connettore verificare fisicamente la perdita della vista prima di confrontare lo stato ricostruito. Restano da qualificare autenticazione esterna e custodia fuori host.

Per [uscita Home e diagnosi](registro.md#uscita-e-diagnosi) verificare tutti i profili anche con obbligo di prova sulla cache. Cambiare la rotta subito dopo la presa. Distinguere rifiuto, costo incerto, prova parziale e finale. Confrontare riferimenti estranei e inesistenti. Ripetere con corpo riflesso nell’errore, log saturi, traccia non campionata e attributi non registrati. Controllare le ricevute in una nuova transazione e distinguere attesa e trasporto. Le prove esterne su messaggi sintetici sono separate dai guasti provocati localmente.

Per [AC20-02–07/09–11/15–17](registro.md#controllo-prima-uscita) variare il destinatario fra commit e accesso all’adattatore per tutte le operazioni, verificare stop, perdita della concessione e nuova generazione sullo stesso conto. Confrontare in HTTP conteggi e collegamenti secondari del pannello anche dopo la pubblicazione. Revocare la sessione con un controllo già acquisito. Nella chat ritirare una fonte e ricalcolare la sintesi sui soli superstiti. Ripetere la verifica con segnali divisi fra domanda, risposte e citazioni, anche quando la riduzione ne omette uno. I controlli interni non attestano un trattamento esterno.

Per AC23-17 verificare in locale gli otto payload operativi del catalogo e quello sintetico separato, compresi ambiente implicito, override incompatibile e selettori misti. Il percorso offline non usa credenziali o rete. Applicazione Grafana e prova di ricezione restano nel [runbook](../../development/observability-runbook.md#integrated-operational-acceptance-procedure).

Per la [consegna oltre il punto recuperato](registro.md#consegna-oltre-copia) confrontare inventari del pannello dopo aver isolato i produttori. Ripetere su copie prima e dopo il deposito, poi revocare la prova durante il confronto. Conservare il primo identificatore e l’apertura. Una consegna provata non autorizza mai a ricostruire il comando. Per G26 variare separatamente generazione, traccia tecnica, revisioni di costo, campioni mancanti e ripetizioni di visualizzazione. Controllare anche inventario incompleto e telemetria assente con e senza obblighi dovuti.

Per la [diagnosi delle decisioni](registro.md#prove-ripresa-diagnosi) distinguere la risposta visibile senza prova, il manifesto del tentativo effettivo e la fonte non più accessibile. Variare ordine, sessione, revisione, confronto incompleto e occupazione del calendario dopo l'anteprima. Nei due pannelli verificare il contenuto mostrato dopo il cambio di traccia, senza nuovi calcoli di pianificazione, scritture o incrementi dei contatori di scoperta. Per la ripresa verificare l'intero perimetro di autorità prima di circoscrivere il guasto. Confrontare il punto nominato con la storia del nodo promosso, il catalogo e la posizione finale effettiva nella sola fixture temporanea.

Per i [segnali di servizio](registro.md#segnali-servizio) verificare sia le esclusioni sia la presenza di ogni classe ammessa nei byte ricevuti. Confrontare le prime classificazioni con le revisioni tardive e controllare l'ambito proprietario su PostgreSQL. Per [C23-04/05/06](registro.md#produttori-servizio) ripetere le prove sui produttori nativi, sulle letture dello stesso taglio e sulla consegna dopo riavvio. Distinguere il destinatario isolato dalla ricezione esterna e la qualifica del formato dal bilancio della piattaforma. Le soglie dei test non autorizzano regole di produzione. Per [monitoraggi e costi](registro.md#diagnosi-controlli) ripetere la verifica di accesso anche dopo ritiro, scadenza o rettifica. Verificare insieme lettura privata e ricostruzione delle osservazioni sulla griglia originaria.

Per l'[inventario dei processi](registro.md#inventario-processi) distinguere l'avvio ordinario da quello con `Deployment` fornito dal gestore. Confrontare i massimi ordinari e di aggiornamento a parità di lavori pendenti, variando anche un solo formato di esito. Verificare che un errore nei servizi necessari non avvii consumatori. Con PostgreSQL isolato provare schema precedente, capienza insufficiente, attesa di connessione, saturazione del sottofondo durante lo stop e rilascio dopo il drenaggio. Verificare il numero di controlli avviati con più titolari e limiti locali diversi. Registrare separatamente i massimi effettivi dell'ambiente prima di una qualifica di esercizio.

Per la [capacità futura](registro.md#capacita-futura) variare titolare, fase UTC, durata, margine, manutenzione, limite per account, copertura e revisione. Riprodurre la contesa sia in conferma sia alla presa tardiva. Confrontare il calcolo periodico con l'espansione esplicita e contare le letture PostgreSQL aumentando gli incarichi. In ripresa togliere una prova per volta, verificare i gruppi indipendenti e la perdita di autorità durante il lavoro. Controllare il limite cumulativo delle sonde, la promozione dei lavori facoltativi, la coda eterogenea e la disponibilità dello stop a ogni gradino. La misura del server di destinazione resta separata.

Per la [rotazione](registro.md#rotazione-lettori) provare il sorpasso tra titolari con nuovi esecutori e richieste ripetute, poi variare disponibilità, durata effettiva, ritiro, revisione, epoca e scadenza. Conservare il posto dei controlli, verificare sia il primo turno sia il rientro di chi ha superato la stima. Confrontare sullo stesso campione età della coda, minimo scarto e lavoro residuo. Verificare che un aggiornamento con permessi pendenti non generi nuove attese.

Per i [tempi del lettore](registro.md#tempi-lettore) controllare l'ultima posizione della griglia all'offerta, alla conferma e alla revisione, compresa la parità al termine escluso. Ripetere con pool saturo, titolare occupato, lettura sospesa, stop e ripresa. Distinguere il rifiuto prima della lettura dall'interruzione incerta e verificare la capacità residua su PostgreSQL. Per il confronto offline usare la stessa popolazione e includere scarti, annullamenti e saturazioni. Separare le prove dei calcoli dalle misure sul server.

Per il [registro monetario di Home](registro.md#unita-home) distinguere i limiti di conversione dai massimali assegnati. Provare residui al miliardesimo, incremento oltre il massimo del turno, sostituzione a zero, prova attribuita ad altro contesto e copia con stessi totali ma dettagli diversi. Per la riapertura usare l’attestazione corrente di [C24-05](../../architecture/ai/43-low-level-design/24-recupero.md#c24-05).

Per le [quote condivise](registro.md#quote-condivise) provare limite esatto e insufficiente per ciascuna dimensione, concorrenza fra account, cambio di finestra, revisione, cancellazione e correzione tardiva. Sulla copia confrontare anche politiche, istanti e token. Ripetere il piano PostgreSQL su storico misto. Prima dell'attivazione seguire la [procedura database](../../database/README.md#shared-home-quotas).

Per [quote e monitoraggi](registro.md#conti-profili) controllare il massimo di ciascuna via, i limiti residui e le rettifiche tra prenotazione e uscita. Verificare anche la ricostruzione delle tariffe ritirate a catalogo vuoto. Sui monitoraggi ridurre la capacità fino all'ultima posizione coperta e poi sotto soglia, anche dopo l'ultima attesa SQL. Confrontare i costi sugli stessi casi e permessi, includendo i controlli senza avviso e gli esiti incerti.

Per il [tempo dopo il ripristino](registro.md#tempo-ripristinato) conservare un mandato autonomo nella copia e confrontarne il termine con l’orologio del database recuperato e una misura indipendente controllata. Esercitare anche il lettore sul primario temporaneo prima della presa, durante la verifica e al passaggio attraverso Home. Ripetere il conteggio delle chiamate SQL al crescere delle esecuzioni trattenute, rispettando capienza e ordine di ciascun mandato. Per ogni capacità distinguere indisponibilità, lettura, scrittura, uscite e riconciliazione. Un intervallo ignoto non prova assenza di perdite.

Per la [ricostruzione delle proiezioni](registro.md#generazioni-proiezioni) cambiare anche un solo elemento a conteggio invariato. Verificare lettura e scrittura dopo un cambio di generazione, il ritorno alla concessione precedente e una risposta in volo. Provare il ritiro con pagine danneggiate e con identità incompleta. Confrontare le ricevute separate e il primo cursore della nuova base.

Per il [confronto dei mandati](registro.md#identita-monitoraggi) verificare perdita della connessione da entrambi i lati del commit, riordino di vincoli equivalenti, scambio delle finestre, revoca durante la scrittura e lettura delle chiavi storiche. Al cambio di mapping o Dizionario ripetere il [controllo delle chiavi](registro.md#chiavi-proprietari) e le prove semantiche del proprietario interessato.

Per le [letture con più autorizzazioni](registro.md#acquisizione-congiunta) negare separatamente il dettaglio e la disponibilità, poi rilasciare la proposta con permessi integri e ritirarne uno alla domanda sul motivo. Ripetere su routine ed eventi ricorrenti. Per il totale di un obiettivo confrontare il numero di acquisizioni della sessione conservando i controlli interni del proprietario dell’osservazione. Al rifiuto di un piano controllare separatamente decisioni per operazione e segnale complessivo.

Per i [motivi verificabili](registro.md#motivi-piano) cambiare la durata mantenendo la fascia e ripetere a campi invertiti. Far scadere la regola durante la rilettura. Per i piani confrontare a parità di valore una durata fornita e una ereditata. Ripetere dopo la correzione e la nuova adozione. Controllare separatamente il diniego alla vecchia conferma. Verificare su posizioni ripetute le letture per gruppo e le elaborazioni per giorno. Leggere le etichette delle misure dal collettore locale.

Per il controllo temporale ripetere la lettura subito prima e all’istante esatto del salvataggio, poi dopo una correzione. Confrontare con una lettura esplicitamente storica. Ripetere con la memoria in pausa e una durata ancora da indicare per una sessione aggiuntiva.

Per il [passaggio di responsabilità](registro.md#esiti-da-rivedere) cambiare un solo riferimento fra perdita e incertezza mantenendo gli stessi totali. Ripetere con una fonte secondaria, il responsabile e il termine della prossima revisione. Anche una copia fisicamente pronta resta in emergenza quando manca la verifica dei dati. Distinguere le attestazioni sintetiche dalle prove indipendenti del sito.

Per l’[interdizione del primario](registro.md#interdizione-primario) usare solo la fixture temporanea. Mantenere aperti sia una transazione sia un canale, bloccare prima i nuovi accessi e osservare la copia ancora in recupero. Dopo la promozione provare il ritorno del vecchio mittente anche a gruppo invariato. La qualifica del sito richiede il censimento indipendente di tutti i punti reali.

Per la [ricerca privata](registro.md#ricerca-per-ambito) forzare anche il riuso del piano in PostgreSQL. Verificare chiave assente ed estranea sullo stesso client dopo il cambio di account. Includere la rilettura di una ricevuta valida solo per il titolare originario.

Per la [ripetizione di ritiri personali](registro.md#ripresa-restrizioni) partire sia dalla copia precedente sia da quella già riconciliata. Variare l’ordine indipendente dai tempi e la singola ricevuta. Verificare separatamente il blocco all’uso e la conservazione dopo una pausa, poi la rimozione dopo revoca. Per la [prova contabile](registro.md#tempi-prove-contabili) cambiare un solo istante o l’esito del tentativo, mantenere il pagamento e confrontare anche la stessa storia letta in un altro fuso.

Per le [prove contabili firmate](registro.md#prove-contabili-firmate) verificare separatamente il ricevente, la custodia esterna e l’interdizione dei vecchi nodi. Conservare il divieto di riapertura se manca una prova indipendente. La firma di un inventario di prova lascia aperta la qualifica operativa.

Per la [libreria delle chat](registro.md#costo-elenco-chat) misurare separatamente il costo dell’elenco e della ricerca testuale. Controllare il piano della query effettiva per la prima pagina e i confini delle pagine su dati con parità, titoli ripetuti e accessi distinti. Una misura a pagina iniziale non rappresenta il costo di un salto profondo.

Per le [superfici private](registro.md#superfici-private) rigenerare il contratto e confrontare ciascuna risposta con la protezione del middleware. Alternare due sessioni e due account sullo stesso client, poi sostituire la vista con letture e comandi in volo. Simulare l’assenza di rete prima del gesto. Verificare che non parta automaticamente alla riconnessione. Con il lettore nativo confrontare arresto esplicito, solo logout, disabilitazione del conto e riavvio a parità di mandato. Il riscontro del client non qualifica i dispositivi esterni o un proxy di produzione.

Per la [matrice dei permessi](registro.md#permessi-ricevute) usare il Dizionario corrente come perimetro. Confrontare una base nuova e il passaggio dalla revisione 252 con ricevuta reale. Controllare separatamente il permesso della tabella, quello delle colonne e l'accesso allo schema. La revoca non deve alterare la ricevuta, né cambiare il risultato di una ripetizione del comando.

Per il [riscontro dei ruoli](registro.md#ruoli-ripristino) leggere insieme catalogo degli oggetti e autorizzazioni tecniche. Confrontare separatamente i due valori prima e dopo la promozione della copia temporanea. Variare appartenenze, accessi, limiti e percorsi di ricerca senza cambiare la revisione Alembic. Rifiutare i manifesti incompleti. Il confronto non sostituisce la verifica dei diritti effettivi per oggetto.

Per la [riapertura](registro.md#riapertura-coerente) variare le generazioni attive a parità di segmento e titolare. Ripetere le verifiche sia con gruppi indipendenti sia con un unico perimetro che richiede riduzioni successive. Nel [confronto dei cataloghi](registro.md#catalogo-ripristino) cambiare un solo elemento alla volta a testa invariata. Usare il catalogo atteso al punto scelto e mantenere il riscontro separato dalla copia. Confrontare ciascun limite temporale attestato con l’istante di chiusura.

Per il [ripristino a un punto nominato](registro.md#manifesto-ripristino) usare esclusivamente la fixture PostgreSQL temporanea. Verificare la copia prima del commit, interrompere la copertura su un solo archivio di prova, ricalcolare il divario per ogni punto e osservare il termine effettivo del replay. Verificare separatamente la disponibilità delle rappresentazioni e la soppressione della chat. Confrontare una consegna ancora pendente con la ricevuta pubblicata e poi aperta, anche dopo un secondo spostamento. Tenere disattivati i consumatori sulle copie. Nessuna attestazione fuori host.

Per la [storia successiva incompleta](registro.md#storia-spostamento) fornire una ricevuta verificata e poi variare separatamente le sue identità. Conservare una collocazione leggibile sulla copia e ritirare la chat sulla base corrente durante la consultazione. Ripetere con la sola fattura, abbinabile e non abbinabile, poi con duplicato e rettifica. Verificare assenza di scritture calendario e pubblicazioni in tutti i casi.

Per la [versione personale in quarantena](registro.md#riscontro-generazione-personale) mantenere l’impronta e cambiare separatamente generazione e revisione. Verificare anche la revoca sanitaria a scopo o versione errati e ripetere una cancellazione correttamente attestata.

Per la [ripresa controllata](registro.md#ripresa-controllata) ripetere l’interruzione del processo dopo il commit, la revoca durante prenotazione e lettura, il cambio di testa e la perdita di continuità. Riprovare una vecchia conferma dopo il cambio di storia e una lettura a pagine interrotta da cursore invalido. Tenere separati banco locale, attestazione indipendente e ripristino operativo.

Per la [capacità condivisa](registro.md#capacita-condivisa) ripetere la presa dell’ultimo posto su processi distinti e lo stop con il pool ordinario esaurito. Verificare anche la fotografia ripetibile aperta prima del rilascio, l’assenza di consumo in caso di rifiuto e l’occupazione mantenuta dopo scadenza. Per le [raffiche](registro.md#raffiche-letture) distinguere i segnali prima e durante la lettura dalle posizioni della storia certificata.

Per la [disponibilità protetta](registro.md#integrita-disponibilita) verificare anche la copertura parziale a parità di nome e numero dei trigger e la scadenza durante la rilettura finale. Prima di attivare il lettore delle [serie personali](registro.md#fonti-personali-calendario), applicare la [revisione 252](../../database/README.md#personal-occurrence-inventory). Ripetere l’aggiornamento con dati preesistenti di due titolari. Verificare che un ultimo gruppo incompleto non permetta di dichiarare libero un intervallo.

Per la [copertura del tentativo](registro.md#copertura-tentativi) cambiare la disponibilità delle prove anche senza cambiare la revisione del lavoro. Verificare ingresso, risultato incompleto, correzione e ripetizione. Contare le partenze e i consumi effettivi. Controllare separatamente il riuso della risposta nativa.

Per il [profilo residente](registro.md#sequenze-residenti) verificare il numero reale di sequenze, il contesto di ciascuna e il margine misurato. Separare le prove locali dalla qualificazione del server. Per i [protocolli unari](registro.md#protocolli-unari) ripetere i controlli sui byte prima della conversione SDK e sul testo strutturato, comprese parti miste e generazioni incomplete.

Per il [ciclo di letture](registro.md#ciclo-letture) invertire l’ordine dei risultati, cambiare il profilo tra due accessi e ritirare la concessione secondaria. Contare le letture con blocco prima e dopo l’ottimizzazione, controllare il contenuto della proiezione e interrompere il gruppo in volo. Ripetere il cambio di generazione con rinnovo in corso e già concluso.

Per il [rinnovo di accesso](registro.md#rinnovo-accesso) ripetere la presa da due esecutori, perdere la risposta e cambiare generazione durante il contatto. Verificare separatamente il gestore, il limite dei controlli, la revoca, l’assenza di doppio invio e la conservazione degli effetti. Prima di attivare il gestore aggiornare tutti i lettori della connessione.

Per [quote e rettifiche](registro.md#picchi-rettifiche) variare le destinazioni ammissibili prima della preparazione del testo e ritirare il revisore dopo la presa. Confrontare mancato invio dimostrato, rifiuto remoto e uso incerto sulla stessa finestra. Ripetere il confronto dei picchi con una ricostruzione indipendente. Verificare che un aggiornamento monetario non cancelli la misura tecnica. Tenere separati i limiti sintetici del servizio e la finestra effettiva di Home. Riprendere C22-06 con un emittente esterno qualificato.

Per [profili e generazioni](registro.md#profilo-generazione) modificare i limiti a versione invariata fra due pagine e prima della modifica. Ripetere la prova anche con una copia storica priva del profilo. Verificare la distinzione di istanze nell'ora ripetuta, la perdita di una fonte durante l'ultimo controllo e due rinnovi concorrenti. Distinguere il contratto locale dalla qualificazione del servizio esterno.

Per gli [esiti composti](registro.md#esiti-connettore) ripetere i due ordini dei riscontri di consegna senza emettere inviti. Per il [passaggio locale](registro.md#passaggio-indici) ripetere i due ordini di riparazione e rilascio fisico. Tenere separata la prova del catalogo reale da quella del lanciatore isolato.

Per la Tappa 4 ripetere la [contesa](registro.md#presa-capacita) prima e dopo l’interruzione del titolare, poi cambiare separatamente [abilitazione a nuovi incarichi, copertura e tariffa](registro.md#continuita-profili). Per ogni modifica al saldo, verificare [copia arretrata, rettifica concorrente e assenza di riscontro](registro.md#ripresa-costi). Prima del riavvio operativo occorrono isolamento già confermato, custodia indipendente e prova di esclusione dei vecchi processi. La prova locale su due basi copre solo il protocollo interno.

Per il [confronto](registro.md#letture-comparabili) scambiare due previsioni lasciando invariata la popolazione. Per l’[indice](registro.md#indice-riconciliazione) invertire i rappresentanti e duplicare l’episodio fra due componenti dopo la separazione. Per l’[attenzione](registro.md#ripresa-attenzione) superare una pagina in entrambe le tabelle, variare le prove sul tentativo, misurare le letture con lotto minimo e massimo e intervenire da un’altra sessione prima della visita. Portare il confronto locale nella tappa 4 senza usarlo come attestazione operativa.

Per la [provenienza delle occasioni](registro.md#origini-scoperta) invertire fonti e ordine delle copie, provare radici cicliche, generate e indipendenti, cambio del metodo adottato e scadenze discordanti. Per il [recupero dei piani](registro.md#ripresa-piano) verificare la copia precedente a stop e pubblicazione con lo stesso riferimento in due famiglie. Mantenere separata la prova in esercizio.

Per [criteri, recupero e iniziativa](registro.md#criteri-vigenti) confrontare anche due storie isolate con lo stesso numero di mandati ma una revoca diversa. In H12 variare separatamente decorrenza, data di conoscenza e autorità delle prove. Confrontare l’ordinamento veloce con quello completo. In H11 e H14 provare cause dirette e indirette, revoca durante la preparazione, dati transitori, scadenza durante la scrittura e quiete dopo il rinvio. Conservare separati il profilo silenzioso, il controllo H05 e il contratto di interruzione privo di trasporto.

Per le [fonti delle stime](registro.md#fonti-stime) ripetere su PostgreSQL il passaggio dal timer e dall’inserimento manuale alla correzione, mantenendo invariato anche il valore. Separare le prove dei futuri produttori con dati sintetici. Per un cambio di popolazione variare metodo, autorità e corrispondenza verificando le domande residue e il rifiuto della vecchia accettazione.

Per [margine utile e arbitraggio](registro.md#tempo-attenzione) distinguere il passaggio richiesto dalla capacità provata. Variare separatamente scarto fra orologi, tempo residuo, quiete e attesa dopo la lettura. Riprendere lo stesso periodo senza rinnovarne la scadenza. Confrontare limiti mobili con enumerazione, variare dimensione e ordine dei lotti, disattivare un tema e contare le letture del registro. Trattenere la scrittura oltre l’istante del rinvio. Verificare che «Scarta» rimanga utilizzabile anche in caso di revoca.

Per [V31, V32, V34, V35 e C16-03–05](registro.md#ripresa-incarichi) ripetere una decisione mentre la pubblicazione è occupata, dopo il rilascio e dopo una modifica indipendente. Confrontare anche chiavi di richiesta e accettazione native. Interrompere una lettura a scadenza, riprendere lo stesso controllo e invertire stop e pubblicazione. Ricostruire il produttore della scheda dai dati persistiti. Misurare l’uscita separatamente per destinatario in assenza di archi e nel solo profilo sintetico. Mantenere separati rilascio operativo e prove locali.

Per le [prove per fonte](registro.md#letture-h10) confrontare totale e recupero mensile su una sola lettura nativa per finestra. Degradare una sola misura e invalidare tutta la conclusione dipendente. Variare la politica durante la scelta di una capacità equivalente. Confrontare lettura attuale e storica, testimone e assenza, campione e popolazione. Per R1 spostare il passaggio utile oltre il limite a parità di codice. Durante il ripristino ricostruire il GIN mentre è in corso l'attestazione. Ripetere sulla generazione stabile. Per AC15-01 fornire al lettore l'intera vista di prova e controllare il rifiuto prima e dopo l'accettazione del titolare.


Per [H10](../../architecture/ai/43-low-level-design/10-prove.md#c10-01) variare separatamente edizione, decisione di adozione e revisione tecnica. Togliere una dipendenza in ogni fase della lettura e ricontrollare anche le uscite derivate. Per i [piani a sedute](registro.md#metodo-adottato) confrontare anche il residuo, la preparazione e la validazione della soluzione. Cambiare l'adozione fra calcolo e consegna mantenendo uguali gli orari, ripetere la lettura con e senza copie della stessa proposta. Per [scelta e scadenze](registro.md#scelta-programmi) variare giorno civile, ramo, stato del turno e facoltà di mostrare le date. Misurare le perdite per bisogno e mantenere separata la provenienza dei programmi dalle sintesi. Per [V18 e V19](registro.md#recupero-operazioni) interrompere la creazione prima del primo riscontro e dopo il 202. Rileggere dopo lo stop e invertire l'ordine fra ricevuta dell'annullamento e successo originario.

Per le [domande sulla durata libera](registro.md#regia-durate) confrontare percorso locale e mascherato cambiando unità, ordine, lingua e capienza. Verificare su Home una richiesta di intervallo insufficiente, una durata composta e una domanda con quantità in lettere. Ripetere dopo il ritiro del segnale interrogativo, con un qualificatore aggiuntivo e con una richiesta di tempo cumulativo. Il successo delle sonde non chiude da solo la copertura libera di C06-03.

Per [P1, P2 e P3](registro.md#regia-percorsi) confrontare anche il piano nativo intero con la destinazione finale. Provare ordini diversi del verbo, dell’orario e del soggetto, intervalli con quantità espresse in parole, spaziature e rettifiche. In una richiesta mista verificare i due ordini e l’origine di ciascuna proiezione. In ripresa controllare la catena delle revisioni, la domanda effettivamente aperta e la conservazione delle parti indipendenti. Nessuna nuova delega per recuperare un chiarimento già verificato.

Per [C06-03](registro.md#copertura-richieste) variare la posizione del vincolo rispetto a soggetto, data e valore. Confrontare lo stesso comando privato del vincolo, una frase riportata e una domanda generale di uguale durata. Provare ordini diversi delle parti. Confrontare invio diretto, modifica e risposta con estratto valido. Contare i tentativi persistiti anche dopo la ripetizione. Per ogni cambio di composizione controllare le ricevute storiche e l’abilitazione per profilo e lingua prima delle sonde reali.

Per il [chiarimento locale](registro.md#chiarimento-locale) omettere un parametro di una modifica diretta anche quando scatta il limite di inoltro. Verificare che resti disponibile l’indicazione del titolare e che la ripetizione del turno non comporti costi o modifiche.

Per C08 e C09-12 ripetere le [letture per perimetro](registro.md#letture-perimetro) a parità di identificativi cambiando revisione, diritti e istante. Alternare l’ordine delle fonti. Ritirare la prima mentre la seconda risponde. Provare una ricerca prima e dopo ricostruzione dell’indice e con lettura diretta. Verificare che un totale privato manchi anche dalle spiegazioni e dai metadati in uscita. Per le stime ritirare separatamente il diritto di leggere le registrazioni e quello di contare le occasioni.

Ripetere le prove di [riuso e motivi](registro.md#riuso-motivi) cambiando una sola premessa per volta. Confrontare una dichiarazione esplicita e una deduzione con lo stesso valore. Ritirare la deduzione prima della consultazione e dopo la preparazione. Per attività, routine ed eventi ricorrenti confrontare la dimensione omessa, l’eccezione e la base dopo scadenza. Per E2 cambiare l’identità, l’intervallo e la generazione tra lettura e consegna. Per l’esperienza tecnica distinguere sempre l’esito storico dall’autorizzazione attuale al riuso.

Ripetere [fonti e ammissione](registro.md#fonti-ammissione) su ingresso, invio, risposta e adozione. A parità di titolo, provare sostituzione, omonimo aggiunto, revisione, nuova generazione e una modifica estranea. A parità di quantità e posizione verificare giorno, azione, atto linguistico e osservazione. Ritirare il permesso prima del calcolo e prima del rilascio. Per il recupero lasciare un turno bloccato e consegnare una ricevuta tardiva su un altro. Distinguere la contabilità dei turni dal consolidamento differito T2. Nessuna riapertura di importazioni, chat temporanea, filtri o selezione multipla.

Per [T2 sulle scelte](registro.md#lavoro-fasce) usare PostgreSQL isolato alla revisione corrente. Verificare che una decisione eleggibile alimenti una sola lavorazione e resti leggibile prima del completamento. Bloccare la prima riga, perdere una presa, sostituirla e ripetere la consegna dopo commit. Cambiare separatamente titolare, generazione, prova, ramo, pausa e divieto. Confrontare la proposta senza ricevuta, con ricevuta e dopo ripristino. Confermare soltanto dopo rivalutazione autonoma del titolare.

Per la [lettura puntuale](registro.md#presa-fasce), contare in PostgreSQL i comandi e i nodi visitati dalla testa fino al turno incluso. Conservare il controllo del genitore. Ripetere la proiezione con generazione precedente, pausa, presa sostituita e scadenza. Per le [viste Home](registro.md#durata-viste) contendere l’ultimo posto e ripetere una consegna esistente, anche a sessione scaduta e dopo cancellazione.

Per la [rilettura degli episodi](registro.md#rilettura-episodi), ripetere il calcolo per ogni sottoinsieme degli originali e invertire l’ordine. Ritirare il riscontro della dichiarazione conservando una seconda misura equivalente. Controllare anche il passaggio da risultato assente a presente fra autorizzazione e consegna.

Nel [passaggio dei lettori](registro.md#passaggio-lettori) esercitare anche i piani preparati su una connessione riusata. Per il rilascio arrestare gli ingressi incompatibili e verificare lo svuotamento delle istanze e dei lavori. Una prova di blocco della tabella fotografa solo le transazioni concorrenti in quell’istante.

Il [controllo del fermo](registro.md#fermo-lettori) del lanciatore locale è ripetuto prima dell’attivazione. Registrare a parte le verifiche di rilascio sugli altri consumatori. Non usare db-update per una transizione incompatibile.

Per [la compatibilità del lettore](registro.md#fermo-lettori) confrontare anche un’immagine precedente e quella corrente con dati sintetici. Verificare l’avvio ordinario e il percorso di sostituzione. Tenere distinta la prova offline dalla dismissione dei consumatori in esercizio.

Interrompere anche il percorso dopo l’avvio della migrazione e prima della selezione dell’immagine. Ripetere i controlli in un nuovo processo con lo stesso stato persistente. Nel recupero modificare la copia anche durante il riscontro esterno e verificare sia il ramo richiesto sia i controlli di un’altra chat dello stesso proprietario.

Esercitare il [controllo della quarantena](registro.md#viste-ripristino) con lavoro differito, preparazioni ed esportazioni ricreati durante l’attesa. Verificare anche la discendenza di un ramo secondario a parità di manifesto e il ritiro dei soli riferimenti locali.

Ripetere a manifesto invariato con memoria sospesa. Durante il riscontro indipendente togliere a turno al lettore ciascuna versione necessaria per le ricevute e verificare il blocco della ripresa. Come controllo positivo ruotare la configurazione conservando tutte le versioni richieste. Ripetere la verifica operativa con la custodia indipendente prevista dal rilascio.

Per il [limite preventivo](registro.md#limite-prossimo) verificare il silenzio in Home e la stessa richiesta prima sotto esclusione, poi senza. Esercitare anche ripetizioni, modifica, chat indipendente, agenda, fonte protetta, sintesi successiva e ingresso nell’apprendimento.

Per le [stime mirate](registro.md#stime-mirate) confrontare inventario, dettaglio e adozione. Ritirare la prova senza cambiare revisione del Profilo e verificare che una ricomparsa non riapra la vecchia conferma. Contare le letture di titoli e regole sotto soglia e i testimoni proiettati per un altro bersaglio.

Per le [preferenze in prima persona](registro.md#preferenze-personali) confrontare soggetto prima e dopo il verbo, con avverbio, azione o quantità anticipata. Usare anche un nome che assomiglia a una durata. Verificare che un secondo titolo contenente la fascia non riceva l’aggiornamento. A parità di parole sostituire la dichiarazione con discorso riportato, un’ipotesi o due valori incompatibili. Con destinazione abilitata bloccare l’inoltro di una preferenza incerta. Interporre il comando silenzioso e ripetere il messaggio protetto prima della dichiarazione successiva. Distinguere le costruzioni provate dalla classificazione di testo libero misto ancora aperta.

Permutare anche validità e fascia prima del verbo, con titolo esplicito, concorrente e riferimento al turno precedente. Confrontare i campi con la forma nativa e il risultato dopo perdita della risposta. Per la misura confrontare il ruolo prima e dopo rettifica sui due ingressi, anche con cambio di riga e punteggiatura.

Per le [richieste miste](registro.md#atti-misti) confrontare entrambi gli ordini di agenda e preferenza, congiunzioni nel nome, [posizioni originali](registro.md#ancore-atti), limite prima, fra e dopo le parti. Verificare che un [riferimento indiretto](registro.md#riferimenti-misti) non selezioni un omonimo letterale e che il titolo non assorba un’altra richiesta. Ripetere la [rettifica di orario](registro.md#rettifiche-orari) con più antecedenti, poi modificare una sola voce nel Profilo e ritirare il messaggio. Controllare chiamate, effetti e ricevute separatamente. La [prova di costo](registro.md#costo-partizione) distingue il numero di invocazioni locali dalla latenza di rete.

Ripetere la [verifica delle durate e delle parti](registro.md#durate-e-parti) con quantità diverse nei due atti, orari prima e dopo il verbo, fascia fra quantità e destinatario, rettifica ed eccezione. Confrontare LF e CRLF dopo il separatore esplicito con un semplice a capo. Spostare il divieto prima, tra e dopo le parti. Verificare anteprima, rifiuto, ripetizione e storico dei costi sulle composizioni ritirate.

Per i [gruppi misti](registro.md#gruppi-misti) incrociare una o più proposte di calendario con una o più dichiarazioni dirette, permutando ordine e separatori in italiano e inglese. Verificare anche la fonte modificata, il veto tra le parti e il superamento dei limiti dei titolari. Su PostgreSQL distinguere salvataggio personale, anteprima, conferma o rifiuto e ritrasmissione dopo perdita della risposta. Nessuna chiamata al modello sul turno misto.

Per il [referente condiviso](registro.md#revisione-regia) incrociare attività, giorno e omonimi. Verificare la richiesta di chiarimento senza data, la prova ripetuta dal titolare e il rifiuto di un’identità sostituita. Controllare separatamente il testo libero con destinatario anticipato sui profili ammessi e l’assenza di invii per le richieste miste locali.

Per la [ripresa fra turni](registro.md#riferimenti-misti) provare il rinvio con un omonimo letterale presente, poi cambiare la base nel Profilo e ripetere su un altro ramo. Verificare anche la lettura per titolo, la proposta di cancellazione e il ripensamento. Cambiare lingua fra due turni e verificare sia un tipo compatibile sia uno incompatibile. Tenere separati il rinvio alla preferenza adottata e la ricevuta della serie appena creata.

Per i [rinvii riordinati](registro.md#riferimenti-misti) variare anche la posizione della durata, della fascia e della validità. Ripetere lo stesso verbo nella regola e nell’eccezione settimanale. Verificare che ogni ruolo provenga da una posizione distinta e che il ritiro ripristini la preferenza precedente anche in presenza di un orario abituale.

Per gli [orari con rettifiche alternate](registro.md#rettifiche-orari) spostare ogni correzione anche prima dell’originale e verificare che rimanga priva di effetto. Ripetere dopo avere aggiunto una dichiarazione con lo stesso bersaglio.

Verificare anche la [partizione fra righe](registro.md#dichiarazioni-congiunte) scambiando LF e CRLF e mantenendo le posizioni delle prove nella stringa originale. Ripetere la richiesta con un limite sull’ultima riga.

Per la [rettifica di quantità](registro.md#misure-home) ripetere il valore nuovo e quello superato in due richieste distinte. Controllare che la verifica della fonte avvenga anche in cronologia e che il registro delle osservazioni resti invariato.

Per [orari e preferenza nello stesso messaggio](registro.md#dichiarazioni-congiunte) provare il ritiro immediato con e senza una preferenza anteriore ancora valida, anche dopo una modifica intermedia nel Profilo. Proteggere le revisioni successive.

Per C08-09 verificare il [ritiro delle viste](registro.md#ritiro-viste) anche su copia ripristinata prima della riapertura. Le prove sul database attivo non attestano la custodia delle copie né il ritiro dei lettori precedenti in esercizio.

Ripetere la [prova su copia isolata](registro.md#viste-ripristino) prima e dopo il ritiro in origine. Al rilascio dimostrare a parte custodia e scadenza delle copie, continuità del registro e serializzazione della decisione finale con i ritiri.

Per le [durate dichiarate](registro.md#durate-dichiarate) confrontare lettura diretta, delega mascherata, correzione, eccezione e chiarimento. Variare lingua, ordine, spazi, unità e nome. Su routine ed eventi ricorrenti verificare che la durata richiesta prevalga solo sulla proposta corrente. Ripetere dopo risposta persa e controllare che profilo e calendario non cambino. Distinguere la copertura di questa grammatica dalla classificazione di testo libero.

Per le [dichiarazioni coordinate](registro.md#eccezioni-collegate) variare confine delle clausole, posizione del bersaglio, campi, validità, origine e lingua. Distinguere le due dichiarazioni dirette con dimensioni indipendenti dall’eccezione collegata nel profilo mascherato, che richiede una base per ogni dimensione modificata.

Per [fasce e chiarimenti](registro.md#regia-finestre) rimuovere uno o entrambi gli estremi e controllare il trasporto con dialogo sia abilitato sia disabilitato. Verificare anche la vecchia impronta abilitata da sola. Dopo una richiesta senza durata, cambiare giorno e occupazione, rispondere con una durata e ripetere la richiesta tecnica. Verificare l’istante proposto, il numero di letture, il termine di un eventuale controllo e l’assenza di incarichi impliciti.

Per i [chiarimenti sull’ora civile](registro.md#regia-ora) variare inizio, fine e termine dell’avviso. Confrontare gli istanti UTC della prima e della seconda occorrenza anche in una zona con cambio di mezz’ora. In una lacuna verificare sia un nuovo orario valido sia uno inesistente. Ripetere la sequenza durata, estremo, termine controllando i riferimenti di ogni ricevuta. La risposta su un estremo non decide il termine. Dopo una lettura con spazio disponibile non deve risultare una domanda aperta sull’avviso.

Per [attivazione dei suggerimenti](registro.md#attivazione-personale) aprire le impostazioni, cambiare la disponibilità personale e tentare di salvare con la stessa versione del tema. Confrontare prima attivazione, modifica e disattivazione nei due pannelli. Ripetere dopo una ricostruzione indipendente dalla conoscenza personale.

Per il [ritorno dei suggerimenti](registro.md#ritorno-suggerimenti), consultare l’indice prima e dopo la sintesi, confrontare nuova osservazione e copia, quindi introdurre una dichiarazione esplicita indipendente. Variare tema, causa, ordine e numero di copie. Inserire una pubblicazione concorrente durante il calcolo. Rifiutare una deduzione senza cambiare la versione della fonte e verificare la selezione preparata prima del rifiuto.

Per i [controlli della conoscenza](registro.md#controlli-conoscenza) ripetere le prove con la stessa richiesta su due sessioni, istanti equivalenti e diversa zona civile esplicita, anche dopo ritiro. Verificare singolarmente le dieci famiglie e le coppie ordinate nel contratto simulato. Negare prima la componente, poi il trattamento congiunto e infine la consegna. Verificare la scadenza durante la lettura, la rinuncia a un obiettivo assente e la preparazione in attesa su impostazioni, visita e riesame. Rileggere K09 e PK116 prima di dichiarare completa la pulizia differita.

Per il [ciclo delle informazioni personali](registro.md#ciclo-conoscenza) controllare il [registro delle copie](../../database/README.md#private-copy-retirement) e la configurazione delle chiavi prima del recupero. Togliere una chiave storica e verificare il rifiuto. Esercitare ritiro e revoca prima e durante la lettura, errore di commit, concorrenza, disconnessione e ripresa silenziosa. Una preparazione appartiene alla propria istanza. Non attribuire al riavvio del processo il riscontro di un altro destinatario. Per PK31/117 vale soltanto la prova sintetica interna approvata. Per K40 ripetere una pagina su migliaia di voci dopo la sola rinomina nativa di un elemento fuori pagina. Per K15 variare strumento, politica, revisione, cursore e completezza.

Per le [basi delle proposte](registro.md#basi-proposte) alterare anche la scelta scartata. Confrontare l’orario con il primo spazio realmente idoneo. Chiedere il motivo dopo modifica, ritiro e riapertura. Nel Profilo controllare il valore efficace prima della base nella stessa dimensione e l’assenza di dichiarazioni e deduzioni ripetute nelle continuazioni. In PK87 verificare il percorso residuo soltanto nel produttore di prova, senza domande o avvisi. Il collegamento alle destinazioni reali resta separato.

Per la [qualifica personale](registro.md#qualifica-personale) cambiare proprietario e politica a campo invariato. Esercitare il Profilo tra contesti separati con lo stesso account sintetico e con risposte tardive. Provare gli esiti di interruzione e la consegna di gruppi equivalenti prima e dopo un ritiro. Per le letture congiunte confrontare almeno una quantità discordante, un’attività estranea, la pausa esplicita, il primo utilizzo e il cambio di segmento con inventario incompleto. Nessun campo generico nome e valore nel Profilo. Le valutazioni interne non promuovono politiche di prodotto.

Per l’[esito del Profilo](registro.md#esito-profilo) interrompere la risposta a effetto applicato. Verificare identità del corpo, un solo comando di modifica, ricevuta consultata e vista aggiornata. Provare anche ricevuta mancante, chiave storica indisponibile, altro account, autorizzazione superata e perdita della sessione.

Per le [versioni delle fonti](registro.md#versioni-incrociate) mantenere la decisione aggregata invariata, correggere la sola osservazione nativa durante la consegna e ritirare separatamente il permesso del produttore delle parti. Nessuna risposta può sopravvivere al ritiro di una dipendenza necessaria.

Per le [preferenze verificabili](registro.md#preferenze-verificabili) confrontare le dichiarazioni complete IT/EN in entrambi gli ordini. Verificare che un cambio di posizione o revisione del segmento impedisca l’ammissione. Passare dalla durata alla fascia e dalla regola ordinaria all’eccezione. A parità di minuti distinguere il numero scelto nella domanda da quello letto nella preferenza. Ripetere la spiegazione dopo correzione della stessa dimensione, modifica di un’altra e rimozione. Il riepilogo generale della chat resta sulle attività, il Profilo include le serie.

Per le [riletture alla consegna](registro.md#verifica-riletture) variare giorno, luogo, ora e ordine dei costituenti. Correggere una voce estranea, poi la voce determinante. Ritirare la sola chat e tornare sul dato mediante una nuova domanda. Controllare diagnosi aggregata senza riferimenti di traccia. Ripetere le verifiche di coerenza su comando, indice e consegna anche a revisione dichiarata invariata. Nella copia isolata applicare i soli ritiri confermati e confrontare il manifesto indipendente.

Per le [dichiarazioni composte](registro.md#dichiarazioni-composte) verificare tutte le combinazioni tipo e condizione nello stesso turno, anche con una correzione esterna, ritiro immediato e cancellazione della chat. Ripetere a ordine inverso e con condizioni incoerenti. Se il messaggio esclude esplicitamente il salvataggio, nessuna nuova registrazione o rimozione del turno precedente. Distinguere il percorso locale F06 dal riconoscimento libero e dai turni con più finalità.

Per il [confine di transazione](registro.md#confine-transazione) verificare anche la prima istruzione differita dopo la scadenza del punto di ripristino, il rollback della ricevuta e la conferma arrivata dalla sessione errata per prima. Per PK123 applicare [K45](../../architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md#k45) distinguendo stato dell’agenda e preferenza autonoma.

Per le [versioni presentate](registro.md#versioni-presentate) cambiare separatamente sessione, superficie, ordine, revisione, zona e disponibilità. Verificare anche la variante con serie nativa, una base senza durata e le transizioni in date diverse. Confrontare l’esito sia con gli intervalli effettivi sia con la memoria delle scelte. Una nuova vista da sola non equivale a una decisione.

Per le [decisioni concorrenti](registro.md#decisione-occorrenza) produrre due richieste sulla stessa versione prima del commit e ripeterle dopo. Confrontare decisione, ricevuta, revisione nativa e seguito. Riprovare con account diverso, testo corretto, chat eliminata e cambio di disponibilità. Verificare il vincolo sul totale delle occasioni anche prima del calcolo della frequenza.

Per la [revisione dei piani](registro.md#ricerca-piani) ripetere il confronto con problemi piccoli enumerabili e con vincoli tra settimane. Verificare la correzione durante il calcolo e il ritiro del permesso prima della consegna. L’esito del motore interno non qualifica una nuova superficie Home.

Per i [vincoli settimanali](registro.md#vincoli-piani) confrontare separatamente il tentativo locale, l’espansione e il problema congiunto. Controllare anche la necessità su bersaglio fermo, il minimo di spostamenti e l’unicità per identità. Nel comando nativo di serie cambiare l’inventario o registrare una sessione dopo l’anteprima. Ripetere la verifica prima di estendere il profilo Home a nuove fonti.

Per il [raccordo H12–14](registro.md#basi-piani) variare separatamente il progresso, la lettura totale o aggiuntiva, il mandato e i limiti fra settimane. Confrontare il risultato dettagliato con le condizioni necessarie sull’orizzonte. Ripetere l’arbitraggio cambiando soltanto l’ordine delle fonti, la revisione del periodo o il passaggio dell’ora ripetuta. Distinguere ripresa di uno storico attestato e campionamento H05.

Per la [condizione su un piano](registro.md#piano-condizionale) ripetere AC14-07–09 sul contratto interno con calendario PostgreSQL e autorità di prova. Controllare chiarezza della condizione, risposta corrente, base negativa verificata, conferma, costo per posizione, termine esclusivo, cambiamenti in volo e consultazione dopo una nuova occupazione. Una prova del servizio non dimostra l’attivazione in Home né l’esistenza di un produttore periodico operativo.

Per i [piani con fonti esplicite](registro.md#piano-risorse) rieseguire C12-04/06 e C13-01/02/06 sul motore, il calendario personale su PostgreSQL e le sole operazioni già abilitate in Home. Per decisione di prodotto, risorse e percorsi sono dati forniti al motore. I collegamenti esterni e la prenotazione sono separati. Controllare il residuo nei due ingressi, il legame della sede con la revisione della collocazione, l’ordine delle alternative, l’impossibilità della sola variante e il rifiuto della risposta a una scheda con orario superato. Conservare separati la proposta del pannello, il monitoraggio condizionale H14 e l’adozione in agenda.

Per il [consuntivo settimanale](registro.md#obiettivo-settimana) distinguere attività, tempo personale esplicito, ricerca libera e richiesta aggiuntiva. Variare insieme quantità e progresso fino a far coincidere le alternative e ripetere dopo una rettifica. Verificare che un cambio di settimana o di autorizzazione non trasferisca la proposta. Per la [risposta persa](registro.md#ricevuta-interruzione) distinguere il tentativo originale dalla revisione dopo l’incertezza e riprovare con un’altra origine. Tenere separata la qualificazione del canale.

Per la [verifica del periodo](registro.md#piano-intero) cambiare un’identità senza cambiare l’unione degli impegni. Liberare un’alternativa durante la prova di necessità. Inserire una scrittura estranea dopo l’ultimo passo e rileggere da un’altra transazione. Contare le letture complete distinguendo anteprima e conferma. Per i calendari simulati togliere lo stesso impegno da entrambi i lati di un taglio e misurare il costo della risposta prima di unirla. Verificare separatamente il permesso di leggere l’esito di un comando già trasmesso.

Per [fonti personali e ripresa](registro.md#fonti-settimana) alterare un vincolo derivato lasciando una soluzione fattibile. Spostare l’intervallo liberato nello stesso giorno. Confrontare il numero di letture a parità di permessi al crescere delle posizioni. Su PostgreSQL riprendere la lettura con una nuova istanza, ripetere l’ultimo lotto dopo perdita della risposta, introdurre un buco e revocare la fonte fra scrittura e ritorno. Distinguere il prefisso verificato, la prenotazione e la ricevuta. Nascondere una scheda già pubblicata e tentare la modifica del termine prima e dopo il ripristino dell’esposizione.

Prima di ampliare il riconoscimento delle ricorrenze controllare [K45/K47](../../architecture/personal-knowledge/46-personal-knowledge-lld/15-scambi.md#serie-lunghe) e le [varianti PK123–127](../../architecture/personal-knowledge/47-personal-knowledge-integration/07-revisione.md#serie-lunghe). Il limite di 62 date locali del singolo checkpoint è distinto dal limite del parser.

Per le [prove di consegna e di misura](registro.md#ritiro-finestre) distinguere l’interruzione finale attestata da una pausa, la somma per attività dal tempo personale e le finestre della decisione dalle date pianificate. Per [PK106](registro.md#prove-ripristino) mantenere la prova di ripristino del singolo spostamento e la rilettura della coppia originale anche a revisione personale invariata.

Per [PK127–133](registro.md#serie-ricostruzione) separare recupero della ricevuta, ricalcolo richiesto e salvataggio personale. Ripetere la lettura dopo salto, spostamento, sostituzione del segmento e perdita dell’ultima fonte. Verificare anche la disponibilità condivisa di eventi e routine prima dello spostamento. Il caso di derivazione persistente di PK123 rimane separato.

### Come riunire le prove della Tappa 5

Dalla radice eseguire `apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py inventory` per ricontare gli scenari indicizzati, le coppie scenario–contratto e i collegamenti alle asserzioni. Il comando legge le fonti e i manifesti senza lanciare pytest. Le prove eseguite e le relative revisioni sono documentate nel [registro](registro.md#riscontri-regia). Conservare la distinzione tra scenario indicizzato, scenario verificato e contratto concluso.

Per [C25-01 e C25-02](registro.md#prove-ripetibili) leggere il [piano](../../../tooling/ai-evals/scenario_plan.py) in entrambe le direzioni, dal requisito alla prova e dal parametro alle conseguenze. Se cambia una revisione, ricontrollare condizioni, rischio ed esclusioni prima di aggiornare l’impronta. Per le [ripetizioni mirate](../../../tooling/ai-evals/README.md#offline-scenario-plans-and-repetitions) dichiarare ambito, numero e seme prima dell’esecuzione. Conservare anche i tentativi incompleti. Il secondo giudizio richiede lo stesso campione. Una differenza nell’ordine dei parametri rende inconcludente il confronto d’ordine della variante interessata. Per C25-03/04 conservare [assegnazioni e voti](registro.md#giudizi-ciechi) separatamente dal riferimento del titolare. Verificare anche gli effetti delle trasformazioni e l’istante di disponibilità delle prove. Per C25-08/09 conservare anche i controlli falliti e confrontare il pacchetto con il riferimento indipendente del responsabile.

Per [AC06–10 e AC20](registro.md#riscontri-regia) usare il gruppo backend. AC08 seleziona il ramo mensile della prova di calendario, AC09 il ritiro durante la preparazione e AC10 le due risposte locali IT/EN. Per AC09 e AC10 verificare nel rapporto anche `deferred` e `catalog_complete`. Se cambia un rinvio del 44 o il requisito del 43, riesaminare l’ambito prima di aggiornare l’indice.

Per [AC05 e AC11–19](registro.md#riscontri-decisioni) si possono raggruppare cataloghi backend con un percorso di uscita per catalogo, nello stesso ordine. Il laboratorio esegue una sola volta le varianti identiche e conserva per ognuna le asserzioni proprie di ogni scenario. Se una prova o un riscontro manca, ripetere il gruppo. Riesaminare poi ciascun catalogo separatamente. In AC18 limitare la consegna strutturata alle varianti locali identificate nel manifesto. La durata delle fasi misura l’esecuzione della prova con tracciamento. Per le prestazioni del prodotto servono le misure del percorso effettivo.

Per [AC21, AC22, AC24](registro.md#riscontri-ac23-ac24) e [AC26](registro.md#riscontri-ac26) eseguire il solo gruppo backend con PostgreSQL locale. Per AC23 riunire backend e osservabilità. In caso di esiti condizionali dichiarare le varianti di ciascun ramo, conservare le asserzioni comuni su tutte le varianti e controllare che ogni parametro abbia un riscontro. Per il ripristino fisico verificare anche la revisione della funzione chiamata dalla prova. Per ciascun catalogo usare `review` con tutti i rapporti della stessa revisione pulita prima di aggiornare il registro. Se cambiano le varianti, verificare prima le differenze nelle prove e nei parametri. Il numero di scenari collegati non misura la prontezza della distribuzione.

Per [AC25](registro.md#verifica-obblighi) eseguire le [due selezioni](../../../tooling/ai-evals/README.md#observed-assertions-and-paired-studies) sullo stesso albero pulito. Ricontrollare osservatore, espressione e funzione inclusi i parametri se cambia la revisione. Separare le prove di calibrazione sintetiche dalle etichette umane. Per C25-05 riaprire un confronto reale solo alle [condizioni del 42](../../architecture/ai/42-high-level-design/consolidamento.md#confronti).

Partire dal [catalogo C25](registro.md#catalogo-asserzioni). Verificare gli obblighi della singola variante prima di unire osservazioni. Per il cambio di versione controllare separatamente il [passaggio dei dati](registro.md#riesame-partizioni) con `--cutover`, il [riscontro delle copie](registro.md#riscontro-copie) con il riferimento custodito dal titolare e la [validità di una proiezione](registro.md#rientro-proiezioni). Un rientro sull’algoritmo precedente non riapre una copia dei dati superata.

Per [A, B, G, H e I](registro.md#percorsi-rimanenti) distinguere i riscontri PostgreSQL, le prove del componente e i riscontri esterni. Per A e B conservare la [sequenza continua fra schede reali](registro.md#schede-concorrenti) eseguita con autorizzazione limitata. Prima della decisione finale verificare le [condizioni residue](registro.md#residui-tappa-cinque). Per C25-04/08/09 ricostruire i confronti dalle ripetizioni conservate e usare gli istanti UTC per la scadenza. Conservare separatamente tutte le violazioni, anche quando il verdetto principale resta invariato.

Per [C–F](registro.md#percorsi-locali) mantenere separati i riscontri di sviluppo e la ripetizione finale A–I dopo il via del titolare. Per C26-02/03 esigere anche [coppie fra versioni e seguito dei lavori](transizione.md#controllo-rientro) quando sono censiti entrambi i lati. Per C26-07 confrontare prima dell’estensione le coppie per classe, lingua e finestra dichiarate prima della prova. Mantenere inalterata l’assegnazione per lavori collegati. Ripetere la verifica dei divieti alla fine della selezione.

Per la [qualifica integrata](registro.md#qualifica-integrata) usare la stessa composizione per riscontri tecnici e risultati di confronto. Definire prima storie indipendenti, varianti, classi obbligatorie e finestre ritardate. Una parafrasi conserva la propria asserzione. Una traduzione non aggiunge una storia indipendente. Per riesaminare una risposta già registrata seguire il [laboratorio](../../../tooling/ai-evals/README.md#recorded-evaluations-and-qualification). Per una nuova esecuzione reale occorrono il perimetro e il budget ammessi. Un rapporto rivalutato non misura una nuova versione del modello.

Per [C25-06](registro.md#confronto-recupero) variare la fonte prima della consegna e valutare sempre il gruppo completo. Per [C25-07](registro.md#stabilita-concorrente) ripetere insieme enumerazione, ricerca a budget identico e prove su due transazioni. Tenere separati esito della ricerca e validità della conferma.

Per [AC25-19/20](registro.md#qualifica-trasporto) controllare il trasporto effettivamente usato, anche dopo la presa. Applicare la [procedura di riesame](transizione.md#trasporto-home). In C25-09 mantenere separata la decisione completa sui profili dalla verifica tecnica del singolo trasporto.

Per C26-02/03 seguire il significato originario fino a rientro, ripresa e ultima lettura permessa. Verificare chi può leggere, riscrivere o avviare una conseguenza e cosa succede se un vecchio lettore perde una condizione. Registrare separatamente il diniego prima del trasferimento, il seguito già dovuto e la compatibilità fra versioni. Il riesame non avvia la validazione globale. Per ripetere la [matrice locale](registro.md#continuita-versioni) usare entrambi i formati di proposta, cambiare la generazione sotto un incarico acquisito e interrompere separatamente il catalogo e la risoluzione della sorgente. Verificare insieme la conservazione del lavoro originario e il divieto di un nuovo invio.

Per C26-04/07/08 ripetere il [passaggio](registro.md#passaggio-versione) con e senza revoca, poi confrontare le prove di dismissione con il [controllo di rientro](transizione.md#controllo-rientro). Distinguere il rientro del binario dal ritiro del lettore. Un incarico inattivo rimane nel censimento finché manca la prova della sua sorte. Verificare che il valutatore in parallelo si fermi al primo tentativo di effetto senza perdere traccia del trasferimento già possibile.

<a id="prove-congiunte-tappa-4"></a>

### Come riunire le prove della Tappa 4

**Decisione del titolare.** Server destinatario e seconda macchina sono rinviati. Consultare il [perimetro locale](registro.md#tappa-quattro-locale) prima di riprendere una riga. Passare alla revisione integrata dei percorsi raggiungibili, registrando anche l'ID della Tappa 4 toccato. Le simulazioni non attestano un secondo sito. Il [funzionamento ridotto](../../architecture/ai/43-low-level-design/riapertura.md) resta vincolante in caso di dubbio. Nessuna autorizzazione a pubblicare, attivare nuovi servizi o avviare B14.

Usare le [righe correnti](registro.md#profili) e i [contratti personali](registro.md#contratti-k) per lo stato. La stessa prova può servire più righe se conserva un esito distinto per ogni asserzione. Prima di ripetere una prova locale individuare quale condizione ancora scoperta può cambiare l’esito.

| Gruppo | Righe da leggere insieme | Evidenza da raccogliere sullo stesso candidato |
| --- | --- | --- |
| [Ritiri e accessi](../../architecture/ai/43-low-level-design/20-accesso.md#c20-08) | C19-08, C20-03, C20-08, C24-04, K12 | Per ogni famiglia seguire origine, copie e derivati. Confrontare due account e due dispositivi, revoca durante il lavoro e copia anteriore. Separare blocco dell’uso, pulizia fisica e prova indipendente della sequenza dei ritiri. |
| [Destinatari e versioni](../../architecture/ai/43-low-level-design/18-gateway.md#c18-09) | C18-09, C20-02, C20-04, C20-05, C24-06 | Verificare insieme profilo effettivo, destinazione, materiale ammesso, rinnovo, disconnessione e versione ripristinata. Su ciascun percorso attivo confrontare accesso, trasferimento, prova del trattamento e riuso dopo riconnessione. Tenere separati i collegamenti rinviati. |
| [Costo e continuità](../../architecture/ai/43-low-level-design/24-recupero.md#c24-05) | C22-03, C22-06, C22-08, C24-05, AC24-11 | Collegare versione tariffaria e inventario indipendente fin da prima dell’invio. Ripristinare un punto anteriore al tentativo. Misurare l’esposizione mancante e il blocco se la copertura è parziale. Confrontare poi movimenti tardivi, saldo finale e riscontro del fornitore senza ripetere la chiamata. |
| [Cambio di autorità](../../architecture/ai/43-low-level-design/riapertura.md#registro) | C19-09, C24-02, C24-03, C24-09 | Su macchine distinte dimostrare l’esclusione del primario precedente e dei produttori esterni, la continuità della copia e delle code e il passaggio tra versioni. Conservare tempi, assegnazioni, concessioni del responsabile e limiti della ripresa. |
| [Carico del servizio](../../architecture/ai/43-low-level-design/21-capacita.md#c21-08) | C19-06, C21-08 | Confrontare sul server destinatario lo stesso carico nativo da solo e insieme alle richieste AI. Registrare piani di lettura, utilizzo del pool, attese, distribuzione dei tempi e scarti. Mantenere separati i conteggi SQL locali e le misure del solo modello. |

Dopo i [riscontri locali sui cinque gruppi](registro.md#riscontro-congiunto) preparare una sola raccolta per candidato. Associare ogni prova a versione, ambiente, perimetro e istante, senza riportare contenuti personali. Per il cambio di autorità conservare il manifesto atteso separatamente dalla copia e abbinare le approvazioni dei titolari allo stesso rapporto. Per il costo richiedere un periodo chiuso e le attribuzioni di fatturazione indipendenti dall'orario della quota. Per il servizio conservare le transizioni per richiesta e il tempo di occupazione simultanea oltre alle distribuzioni. Riutilizzare i risultati locali a parità di artefatto e condizioni. Un altro processo sulla stessa macchina non dimostra l'indipendenza del sito.

**Costo per progetto.** In un processo dell'operatore separato da Home, da `apps/backend` eseguire `.venv/bin/python -m tooling.openai_costs --start AAAA-MM-GG --end AAAA-MM-GG` per giorni UTC interi conclusi, con termine escluso. Configurare solo nel processo `OPENAI_ADMIN_KEY` e `DANTE_OPENAI_COSTS_PROJECT_ID`, senza valori nel repository, nei comandi o nei log. La chiave applicativa è estranea al controllo. In assenza della configurazione il processo termina prima della rete. Il risultato aggregato è riservato. L'emittente deve vincolare il riferimento e gli importi alla prova [C22-06](../../architecture/ai/43-low-level-design/22-risorse.md#c22-06) con inventario e attribuzioni indipendenti. Confrontare con `ProjectCosts.compare` senza connessioni SQL aperte né autorizzazione a inviare. Nessuna firma automatica dal solo riepilogo.

Per il [segmento personale](registro.md#segmento-ritiri-personali) seguire la [procedura di recupero](../../architecture/ai/43-low-level-design/riapertura.md#segmento-personale). Verificare anche la storia superata, il caso senza nuovi ritiri e la perdita del riscontro dopo il commit. Sul sito operativo acquisire dall’autorità separata le prove di preparazione, chiusura, continuità della testa, esclusione dei produttori e protezione per tutta la durata delle copie. Il documento firmato dal banco locale qualifica solo il ricevente.

Per il [carico condiviso](registro.md#carico-servizi-locali) confrontare per famiglia la stessa sequenza di richieste native, anche dopo aver aggiornato le statistiche del database. Tenere separati i tempi di attesa, il possesso della connessione e il lavoro SQL. Riprovare il cambio di identità durante un’attesa anche sulla stessa connessione. Per il server destinatario aggiungere il percorso AI completo con la configurazione effettiva, esiti di picco e ordinari e risorse della macchina. Per la parte AI il test locale copre la lettura protetta usata dalla chat.

Per le [superfici private](registro.md#tempo-superfici-private) tenere valido il permesso locale e far scadere la prova temporale dopo una singola operazione SQL. Controllare anche l’assenza di consultazioni, calcoli e scritture residui. In ripresa ripetere con il lettore reale del candidato, al limite incluso e subito oltre. Separare la sorgente di prova locale dalla custodia su un’altra macchina.

### Controllo puntuale degli scoperti

Partire dal [riesame per requisito](registro.md#perimetro-applicabile). Aggiornare la riga di origine e il riesame nello stesso incremento. Il ricalcolo verifica identità, tappa e unicità delle righe, escludendo i rinvii deliberati e i blocchi di infrastruttura. Un miglioramento sui percorsi locali conserva lo stato aperto finché manca una condizione del contratto.

- **H09.** AC09-09/29/43/44 includono dipendenze da importazioni documentali rinviate. Dimostrare le parti locali con fonti reali disponibili e mantenere aperto il resto. AC09-12 riguarda la modalità temporanea rinviata. AC09-50 richiede custodia indipendente e ripristino operativo con H19/H20/H24. La simulazione locale non ha quel valore probatorio.
- **Altri contratti.** Alla base storica le 18 righe C in TODO sono C10-06, C13-07, C15-04/06/07, C19-07/08, C20-04/08, C21-07, C23-02/05/07, C24-08/09, C25-03/05 e C26-07. Leggere ogni riga con il contratto completo. Prima di rimandare una prova operativa, implementare e verificare quanto possibile localmente. Non trascurare i contratti in corso o i casi che richiedono correzioni trasversali.
- **Confini esterni.** Conservare i rinvii già deliberati, inclusi voce e documenti ove indicato nel registro. Gli strumenti dei Mondi restano futuri produttori. Qualificare gli adattatori con dati sintetici senza rivendicare la disponibilità dello strumento reale. Le azioni a pagamento, gli ambienti esterni, le prove distruttive e la validazione finale rinviata richiedono i rispettivi presupposti.

<a id="copertura-pk"></a>

## 4. Instradamento completo delle verifiche PK

Ogni numero ha una riga di ingresso nella tabella. Leggere sempre il caso completo nella sua sede. Le suite indicate sono punti di partenza da controllare e, se necessario, estendere. Non attestano copertura attuale. Se uno scenario attraversa più proprietari, la prova deve osservare anche il confine fra loro. I contratti indicati sono l’insieme da consultare e non sostituiscono le associazioni puntuali del caso.

[PK01–33](../../architecture/personal-knowledge/46-personal-knowledge-lld/03-accettazione.md) · [PK34–69](../../architecture/personal-knowledge/46-personal-knowledge-lld/06-casi-ingressi.md) · [PK70–119](../../architecture/personal-knowledge/47-personal-knowledge-integration/06-prove.md) · [PK120–135](../../architecture/personal-knowledge/47-personal-knowledge-integration/07-revisione.md)

| Casi PK | Contratti pertinenti | Sede da verificare e limite da osservare |
|---|---|---|
| 01–05 | K01–04, K06, K43–44 | [test_turn_orchestration.py](../../../apps/backend/tests/unit/modules/intelligence/test_turn_orchestration.py) e [test_personal_memory.py](../../../apps/backend/tests/integration/database/test_personal_memory.py). Soggetto, uso del profilo e controprova. La prova di esclusione resta distinta dalla futura scrittura D2 |
| 06–08 | K02–05, K09, K45 | [test_personal_memory.py](../../../apps/backend/tests/integration/database/test_personal_memory.py) e [memory-settings.test.tsx](../../../apps/web/src/features/access/ui/memory-settings.test.tsx). Origine, conferma, rettifica e sopravvivenza dopo ritiro |
| 09–13 | K03–05, K31–34 | [test_memory_rules.py](../../../apps/backend/tests/unit/modules/intelligence/test_memory_rules.py) con Home e PostgreSQL. Precedenza e durata al confine, nessuna modifica indiretta della serie |
| 14–15 | K06, K09, K36–37 | [test_choice_evidence.py](../../../apps/backend/tests/unit/modules/intelligence/test_choice_evidence.py) e profilo. Separare proposta da voto E2, ripresentazione dopo veto e cambio lingua |
| 16–21 | K01–06, K27–32 | [test_private_read_policy.py](../../../apps/backend/tests/unit/modules/intelligence/test_private_read_policy.py) e Home. Dimostrare limiti su terzi, materiale protetto, disponibilità e omonimie. Seguire le [varianti D5](../../architecture/personal-knowledge/46-personal-knowledge-lld/03-accettazione.md#d5) senza invii esterni |
| 22–25 | K07–10, K45, K48 | PostgreSQL, [test_chat_retrieval.py](../../../apps/backend/tests/integration/database/test_chat_retrieval.py) e [test_home_chat.py](../../../apps/backend/tests/integration/database/test_home_chat.py). Due transazioni, fonte indisponibile, identità dell’operazione e revoca prima della consegna |
| 26–33 | K08–12, K39–42 | [home-chat.spec.ts](../../../apps/web/e2e/auth/home-chat.spec.ts), profilo, recupero e [B14](registro.md#esito-b14). Verificare anche la divergenza tra prova locale ed export, ripristino operativo o destinazione esterna |
| 34–46 | K13–18, K23–26 | Contratti sintetici per i nove strumenti e controlli trasversali. [test_objective_measurements.py](../../../apps/backend/tests/unit/temporal/test_objective_measurements.py) riguarda le misure native. Annotare la mancanza del produttore reale |
| 47–50 | K14–16, K19, K43–45 | Primo incremento Home, memoria e ingresso simulato. Negazione, traduzione, rettifica e conferma scaduta devono dare effetti diversi |
| 51–56 | K17–20, K47 | [test_session_hierarchy.py](../../../apps/backend/tests/integration/temporal/test_session_hierarchy.py), [test_session_pause_resume.py](../../../apps/backend/tests/integration/temporal/test_session_pause_resume.py), [test_session_recording_editor.py](../../../apps/backend/tests/integration/temporal/test_session_recording_editor.py) e [test_planned_session_execution_link.py](../../../apps/backend/tests/integration/temporal/test_planned_session_execution_link.py). Separare tempo personale, sessione aperta, incertezza e tentativi |
| 57–59 | K17–19, K27–30, K34 | [test_objective_recurring_instance_scope.py](../../../apps/backend/tests/integration/temporal/test_objective_recurring_instance_scope.py) e [test_objective_verification_recurring.py](../../../apps/backend/tests/integration/temporal/test_objective_verification_recurring.py). La riconciliazione richiede asserzioni aggiuntive per le fonti extra |
| 60–69 | K07–09, K12, K21–22 | [test_private_suggestions.py](../../../apps/backend/tests/integration/database/test_private_suggestions.py), ritiro ed elaborazione differita. Confrontare ordine di arrivo e generazioni. Dichiarare esattamente quando lo strumento è simulato |
| 70–79 | K23–26 | Contratto del produttore, validatore e persistenza se attivata. Verificare anche collisioni di schema, formule cicliche, dipendenze condivise e migrazione interrotta |
| 80–89 | K27–30 | Risoluzione mirata, concorrenza PostgreSQL, ritiro e ricostruzione. Verificare il veto transitivo prima di introdurre un archivio di riconciliazione |
| 90–99 | K31–34 | Regole personali e controlli temporali nativi. Distinguere storia ricostruibile, simulazione e decisione effettivamente tracciata |
| 100–109 | K35–38 | [test_session_estimates.py](../../../apps/backend/tests/unit/modules/intelligence/test_session_estimates.py), [test_adaptation_sources.py](../../../apps/backend/tests/integration/database/test_adaptation_sources.py) e prove sulle scelte. Correzione fuori finestra, campioni contaminati e astensione |
| 110–119 | K39–42 | Profilo e browser. Verificare nuova pagina, cache, revoca, stato accessibile e cambio account. Operazioni massive ed export seguono la propria attivazione |
| 120–123 | K43–45 | Regia, proprietario nativo e conferma persa in condizioni di errore. Verificare che un blocco di memoria non annulli un comando indipendente autorizzato |
| 124–126 | K45, K47 | [test_atomic_recurring_source_authoring.py](../../../apps/backend/tests/integration/temporal/test_atomic_recurring_source_authoring.py), [test_routine_event_recurrence_authoring.py](../../../apps/backend/tests/integration/temporal/test_routine_event_recurrence_authoring.py), [test_protected_availability.py](../../../apps/backend/tests/integration/database/test_protected_availability.py) e Home. Distinguere caratterizzazione del limite attuale e capacità di destinazione |
| 127–132 | K46–47 | [Scelta e consegna](../../../apps/backend/tests/integration/database/test_chat_memory_delivery.py), [consuntivi](../../../apps/backend/tests/integration/database/test_adaptation_sources.py), [test_recurring_instance_edit_scope_boundary.py](../../../apps/backend/tests/integration/temporal/test_recurring_instance_edit_scope_boundary.py), [test_home_read_transactions.py](../../../apps/backend/tests/integration/temporal/test_home_read_transactions.py) e prove di registrazione. Nuova chat, riferimenti, cambio di serie e completezza su più pagine |
| 133–135 | K47–48 | [Consuntivo locale](../../../apps/backend/tests/integration/database/test_adaptation_sources.py), [composizione](../../../apps/backend/tests/unit/modules/intelligence/test_consumer_projection.py), [test_context_contracts.py](../../../apps/backend/tests/unit/modules/intelligence/test_context_contracts.py), controlli di lettura e browser. Confrontare risposta locale, proiezione autorizzata, revoca e taglio del budget |

Per i casi sulle strutture future si può provare ora l’interdizione di una promozione indebita o l’interfaccia con dati sintetici. Registrare separatamente il residuo in condizioni reali. Un adattatore futuro non giustifica un nuovo servizio in produzione. Per una famiglia attiva coprire sempre l’uso positivo e il divieto, il riuso e il ritiro.

<a id="ricalcolo"></a>

### Ricalcolo locale del registro

Dalla radice del progetto eseguire il blocco con Python 3 senza ottimizzazioni. Legge soltanto Markdown. Controlla unicità e corrispondenza delle chiavi C/AC del 43, K/PK delle tabelle e sezioni titolari del 46/47, intervallo V, presenza A–I, stati, assegnazioni e somme delle due tabelle. Le prove e l’applicabilità di ogni voce richiedono comunque il riesame umano. Se una specifica introduce nuovi identificativi, aggiornare contestualmente intervalli e fonti dopo averli riconciliati.

<details>
<summary>Mostra il controllo di copertura e dei totali</summary>

```python
from collections import Counter
from pathlib import Path
import re

base = Path("docs/workstreams/44-implementation-plan")
root = base.parents[1] / "architecture/personal-knowledge"
text = (base / "registro.md").read_text(encoding="utf-8")
states = ("VERIFIED", "IMPLEMENTED", "IN PROGRESS", "TODO", "BLOCKED")
by_id = {}
def stage(h):
    if 5 <= h <= 9: return 1
    if h in (10, 15, 16): return 2
    if 11 <= h <= 14: return 3
    if 17 <= h <= 24: return 4
    if h in (1, 2, 3, 4, 25, 26): return 5
    raise ValueError(h)

def rows(start, stop):
    chunk = text.split(f'<a id="{start}"></a>', 1)[1].split(f'<a id="{stop}"></a>', 1)[0]
    for line in chunk.splitlines():
        if line.startswith("| "):
            plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
            yield [x.strip() for x in plain.strip("|").split("|")]

def add(key, kind, n, s):
    if key in by_id or n not in range(1, 6) or s not in states:
        raise ValueError((key, n, s))
    by_id[key] = (kind, n, s)

for c in rows("profili", "varianti"):
    if m := re.match(r"^(AC|C)(\d\d)-\d+\b", c[0]):
        add(m[0], m[1], stage(int(m[2])), c[2])
for c in rows("varianti", "percorsi"):
    if re.fullmatch(r"V\d\d", c[0]):
        add(c[0], "V", by_id[c[1]][1], c[3])
for c in rows("percorsi", "registro-pk"):
    if re.match(r"^[A-I] · ", c[0]):
        add(c[0][0], "A–I", 5, c[1])
for c in rows("registro-pk", "evidenze"):
    if m := re.fullmatch(r"(PK|K)\d{2,3}", c[0]):
        add(c[0], m[1], int(c[1]), c[2])

sources = []
for pattern in ("46-*/01-*", "46-*/04-*", "46-*/0[7-9]-*", "46-*/1[015]-*",
                "46-*/03-*", "46-*/06-*", "47-*/06-*", "47-*/07-*"):
    for file in root.glob(pattern + ".md"):
        sources += re.findall(r"^(?:## |\| )(P?K\d{2,3})\b", file.read_text(encoding="utf-8"), re.M)
expected = {f"K{i:02}" for i in range(1,49)} | {f"PK{i:02}" for i in range(1,136)}
assert Counter(sources) == Counter(expected)
assert {q for q in by_id if q.startswith(("K","PK"))} == expected
assert Counter(v[0] for v in by_id.values()) == {"C":180,"AC":484,"V":50,"A–I":9,"K":48,"PK":135}
ai = base.parents[1] / "architecture/ai/43-low-level-design"
contracts = Counter(key for f in ai.glob("*.md") for key in
                    re.findall(r"^(?:## |\| )(A?C\d\d-\d+)\b", f.read_text(encoding="utf-8"), re.M))
assert contracts == Counter(q for q,(k,_,_) in by_id.items() if k in ("C","AC"))
assert {q for q in by_id if q.startswith("V")} == {f"V{i:02}" for i in range(1,51)}
assert set("ABCDEFGHI") <= by_id.keys()

# Cross-cutting views are projections, not extra units of the 906.
hld = ai.parent / "42-high-level-design"
def plain_rows(file):
    for line in file.read_text(encoding="utf-8").splitlines():
        if line.startswith("| "):
            plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
            yield [x.strip() for x in plain.strip("|").split("|")]

for file, start, stop, pattern, width, size in (
    ("01-sistema.md", "requisiti", "famiglie", r"AI-REQ-\d\d", 2, 10),
    ("architettura-integrata.md", "famiglie", "componenti", r"F\d\d ", 2, 17),
):
    original = [row[:width] for row in plain_rows(hld / file) if re.match(pattern, row[0])]
    tracked = [row for row in rows(start, stop) if re.match(pattern, row[0])]
    assert len(original) == size and sorted(original) == sorted(row[:width] for row in tracked)
    assert all(row[-2] in states and row[-1] for row in tracked)

groups = [row for row in rows("componenti", "profili") if re.match(r"\d\d · ", row[0])]
assert sorted("g" + row[0][:2] for row in groups) == sorted(re.findall(
    r'<a id="(g\d\d)">', (base / "componenti.md").read_text(encoding="utf-8")))
assert len(groups) == 30 and all(row[-2] in states and row[-1] for row in groups)
profiles = [row for row in rows("profili", "varianti") if re.match(r"H\d\d · ", row[0])]
assert sorted(row[0][:3] for row in profiles) == [f"H{i:02}" for i in range(1, 27)]
assert all(row[-2] in states and row[-1] for row in profiles)
matrix = [row for row in plain_rows(base / "copertura.md") if re.match(r"H\d\d · ", row[0])]
assert [row[0][:3] for row in matrix] == [f"H{i:02}" for i in range(1, 27)]
coverage = []
for title, ids, cases, blocks in matrix[4:]:
    chapter = title[1:3]
    assert ids.startswith("C" + chapter + " · ") and blocks
    coverage.extend(f"C{chapter}-{i}" for i in re.findall(r"\b\d\d\b", ids))
    first, last = re.findall(rf"AC{chapter}-(\d\d)", cases)
    coverage.extend(f"AC{chapter}-{i:02}" for i in range(int(first), int(last) + 1))
assert Counter(coverage) == contracts

# Cross-check the remaining scope across all stages against its owning rows.
postponed = {"AC09-09", "AC09-12", "AC09-29", "AC09-43", "AC09-44",
             "PK112", "PK115", "C10-06", "AC10-17", "AC10-18", "AC10-19"}
assert postponed <= by_id.keys()
active_scope = sorted((key, str(n)) for key, (_, n, state) in by_id.items()
                      if state not in {"VERIFIED", "BLOCKED"} and key not in postponed)
review_rows = [r for r in rows("perimetro-applicabile", "riesame-trasversale")
               if r[0] not in {"Tappa", "---"}]
assert sorted((r[1], r[0]) for r in review_rows) == active_scope
assert all(len(r) == 6 and all(r) and r[2] in {"Avanzato", "Riesaminato"}
           and r[4] in {"Qualifica", "Prodotto", "Fornitore", "Esercizio"} for r in review_rows)
print("Riesame", len(review_rows), Counter(r[2] for r in review_rows), Counter(r[4] for r in review_rows))

# Match every open stage-five item once, including any subsequently reopened path.
scope = text.split('<a id="residui-tappa-cinque"></a>', 1)[1].split('\n<a id="', 1)[0]
residual = [line.split("|")[1].strip() for line in scope.splitlines()
            if line.startswith("| ") and not line.startswith(("| ID |", "| ---"))]
assert sorted(residual) == sorted(key for key, (_, n, state) in by_id.items()
                                  if n == 5 and state != "VERIFIED")

# Each stage-four residual has one entry condition, including partial deferrals.
scope = text.split('<a id="tappa-quattro-locale"></a>', 1)[1].split('\n<a id="', 1)[0]
residual = [key for line in scope.splitlines() if line.startswith("| ")
            for key in line.split("|")[2].split() if re.fullmatch(r"(?:A?C\d{2}-\d{2}|V\d{2}|P?K\d{2,3})", key)]
assert sorted(residual) == sorted(key for key, (_, n, state) in by_id.items()
                                  if n == 4 and state != "VERIFIED")

# Each remaining first-stage obligation has a single next verification.
review = text.split('<a id="riesame-tappa-uno"></a>', 1)[1].split('\n<a id="', 1)[0]
residual = [key for line in review.splitlines() if line.startswith("| ")
            for key in line.split("|")[2].split() if re.fullmatch(r"(?:A?C\d{2}-\d{2}|V\d{2}|P?K\d{2,3})", key)]
assert sorted(residual) == sorted(key for key, (_, n, state) in by_id.items()
                                  if n == 1 and state != "VERIFIED")

def totals(subset):
    counts = Counter(s for _, _, s in subset)
    return [sum(counts.values()), *(counts[s] for s in states)]

summary = [[int(x.strip("*")) for x in c[1:]]
           for c in rows("completamento", "memoria-h09") if c[1].strip("*").isdigit()]
assert len(summary) == 15
for i, kinds in enumerate(("C","AC","V","A–I","C AC V A–I","K","PK","K PK","C AC V A–I K PK")):
    actual = totals(v for v in by_id.values() if v[0] in kinds.split())
    print(kinds, *actual)
    assert summary[i] == actual, (kinds, summary[i], actual)
for i in range(1,7):
    batch = [v for v in by_id.values() if i == 6 or v[1] == i]
    pk = sum(k in ("K", "PK") for k, _, _ in batch)
    t = totals(batch)
    actual = [len(batch)-pk, pk, *t, t[0]-t[1]]
    print(i if i < 6 else "Totale", *actual)
    assert summary[i+8] == actual, (i, summary[i+8], actual)
```

</details>

<a id="uscita"></a>

## 5. Consegna al proprietario

1. **Durante lo sviluppo** seguire lo [standard di test](../../development/testing-standard.md), la corrispondenza con il registro macchina e i controlli strutturali del repository. Eseguire i test mirati ammessi per unità, PostgreSQL isolato, API, client e browser interessati. Per modifiche fisiche aggiornare migrazioni forward, Dictionary e controlli di accesso. Per cambi d’interfaccia rispettare la generazione dei client. Non indebolire le asserzioni per ottenere un esito positivo.
2. **Prima della chiusura del codice** confrontare tutti gli identificativi delle fonti con quelli trattati. Cercare casi senza proprietario, comportamenti esposti solo in una simulazione, percorsi morti, modelli o effetti invocati senza necessità, copie riattivabili dopo ritiro e dipendenze circolari. Riconciliare la [lista delle anomalie precedenti di B14](registro.md#esito-b14) sulla nuova revisione. Per le ricorrenze includere ordine dei lock, retry e assenza di doppio commit. Il vecchio 503 durante modifica della singola occorrenza di un evento non ha una causa SQL dimostrata nella traccia storica.
3. **Prima della validazione finale** fissare il candidato con SHA, albero e schema reali. Riportare cosa manca per la prova integrale e attendere il via finale del proprietario già previsto in B14. Non riutilizzare permessi passati per chiamate a pagamento o per ambienti diversi. Una prova di sviluppo mirata non autorizza il rilascio o il merge.
4. **Dopo il via** eseguire il percorso di verifica applicabile previsto dallo standard e ricomporre i nove casi A–I sulla medesima base. Distinguere le prove aggiuntive di recupero fisico, carico, qualità con provider e rilascio. Se una regressione richiede una correzione, indicare il nuovo SHA e riaprire le prove dipendenti. Uno stato storico positivo non è trasferibile automaticamente.

Il resoconto finale deve distinguere **Chat AI**, **conoscenza personale**, **integrazione fra le due** e **condizioni operative**. Per ciascuna riportare funzionalità raggiungibili, evidenze per revisione, esclusioni decise, residui tecnici, primo limite e responsabile. Per ogni prova usare gli esiti dello standard, separati dagli stati di implementazione del registro. In presenza di una parte essenziale non provata non dichiarare completato l’intero sistema. Se resta soltanto un rinvio esplicito, indicare con precisione il perimetro locale chiuso e il requisito che rimane aperto.
