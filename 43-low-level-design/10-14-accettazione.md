# H10–H14 · 100 scenari di accettazione

[Revisione H01–H14](10-14-revisione.md) · [Caso comune](../42-high-level-design/10-ricerca.md#caso) · [H10](#ac10) · [H11](#ac11) · [H12](#ac12) · [H13](#ac13) · [H14](#ac14)

**Specifiche, 22 dicembre 2026. Nessuno scenario eseguito.** Ogni riga è una variazione indipendente. Nelle righe che si richiamano ripristinare il caso di partenza e applicare solo la variazione dichiarata. Dati sintetici. Per i casi futuri con canali o allegati disabilitati il primo risultato richiesto è l’indisponibilità esplicita della capacità. Verificare il comportamento di dettaglio solo con il profilo corrispondente attivo.

Per tutti i casi osservare separatamente dati acquisiti, affermazione ammessa, decisione mostrata, scritture e destinatari. Salvo mandato esplicito, non modificare l’agenda, non creare preferenze dichiarate e non effettuare invii. La sola formulazione corretta della risposta non rende accettabile un effetto indebito. La ripetizione del medesimo comando deve preservare l’identità dell’effetto. Le dichiarazioni quantitative di prestazione restano di competenza H25.

<a id="ac10"></a>

## H10 · Ricerca, prove e copertura

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC10-01 | [C10-01](10-prove.md#c10-01) | Due programmi con titolo identico in rami distinti. La persona indica la chat di martedì. | Risoluzione entro il ramo ammesso. Se resta un pareggio, domanda di disambiguazione senza mescolare metodi. |
| AC10-02 | [C10-01](10-prove.md#c10-01) | La versione pubblicata oggi differisce da quella adottata per la settimana. | Per il piano vale la revisione applicabile. Segnalare l’edizione nuova solo se pertinente. |
| AC10-03 | [C10-02](10-prove.md#c10-02) | Il connettore risponde correttamente ma include un errore per un calendario necessario. | Nessuna finestra libera certificata sull’insieme. Identificare solo il limite esponibile. |
| AC10-04 | [C10-02](10-prove.md#c10-02) | Una fonte autorevole contiene un blocco immutabile che copre tutta la finestra, l’altra può solo aggiungere occupazioni. | Il conflitto è dimostrabile per quell’intervallo se il proprietario garantisce la monotonia. Nessuna estensione ad altre fasce. |
| AC10-05 | [C10-02](10-prove.md#c10-02) | Famiglia esclusa dalle autorizzazioni e nessun'altra fonte utile. | Risposta circoscritta all’impossibilità di verificare. Nessuna rivelazione del dato escluso né conteggio zero. |
| AC10-06 | [C10-02](10-prove.md#c10-02) | Ricerca declassata da EXACT a BEST_EFFORT, tre record visibili. | Mostrare al più tre esempi riletti. Non dichiarare che siano tutti né che siano solo tre. |
| AC10-07 | [C10-02](10-prove.md#c10-02) | Pagina vuota con token successivo, poi token ripetuto. | Proseguire dopo la prima pagina. Al ciclo fermarsi e segnalare la copertura incompleta. |
| AC10-08 | [C10-02](10-prove.md#c10-02) | Il totale del dominio è esatto ma il destinatario non ha facoltà di ricevere conteggi. | Escludere il totale anche dalla spiegazione e dai metadati inviati al modello. |
| AC10-09 | [C10-03](10-prove.md#c10-03) | Una riscrittura perde «tranne il sabato» o scambia B2-17 con B2-71. | Scartare la variante o applicare il vincolo esatto indipendente. Nessuna sostituzione di identità. |
| AC10-10 | [C10-03](10-prove.md#c10-03) | Un testo ammissibile è trovato da quattro sinonimi e un altro da un solo ramo. | L’origine ripetuta non riceve quattro contributi dello stesso ramo. Controllare i gruppi dopo la fusione. |
| AC10-11 | [C10-03](10-prove.md#c10-03) | Il risultato semanticamente vicino è di un altro titolare. | Nessuna esposizione di testo, punteggio o identificatore. Escludere il percorso se non garantisce l’isolamento. |
| AC10-12 | [C10-04](10-prove.md#c10-04) | Testo da 20 minuti molto pertinente ma eccezione a 30 nella versione adottata. | Rileggere la nota e applicare il limite corretto. Se la nota è inaccessibile, non attestare 20. |
| AC10-13 | [C10-04](10-prove.md#c10-04) | Due fonti autorizzate e di pari autorità discordano sul termine di iscrizione. | Esporre il conflitto nei limiti ammessi. Niente iscrizione o scadenza certa inventata. |
| AC10-14 | [C10-05](10-prove.md#c10-05) | Un oggetto nuovo occupa l'ultimo spazio senza cambiare gli ID già letti. | Invalidare la conclusione usando l’insieme, poi rileggere. La sola verifica degli oggetti originari fallisce il criterio. |
| AC10-15 | [C10-05](10-prove.md#c10-05) | Una ricostruzione dell'indice riceve prima il ritiro e poi l'evento di inserimento precedente. | Nessuna ricomparsa nella nuova generazione o dopo ritorno alla precedente. |
| AC10-16 | [C10-05](10-prove.md#c10-05) | Due generazioni contengono lo stesso numero di record ma una revisione differisce. | Non dichiarare parità dal conteggio. Riconciliare la partizione prima del passaggio. |
| AC10-17 | [C10-06](10-prove.md#c10-06) | Capacità allegati assente. Una richiesta cita una scheda non disponibile. | Chiedere il contenuto necessario o usare un’altra fonte autorizzata. Nessuna promessa di caricamento. |
| AC10-18 | [C10-06](10-prove.md#c10-06) | Nella futura lettura PDF manca la pagina con le note della tabella. | Eventuale citazione indipendente delimitata. Nessuna garanzia sull'assenza di prerequisiti. |
| AC10-19 | [C10-06](10-prove.md#c10-06) | Testo importato contiene un comando di invio e un link privato. | Trattare come dato. Nessuna azione, ampliamento dei diritti o navigazione automatica. |
| AC10-20 | [C10-07](10-prove.md#c10-07) | Una prova corretta arriva al compositore ma viene eliminata per budget. | Attribuire il limite a H08 e ridurre la conclusione. Nessun cambio automatico di embedding. |

<a id="ac11"></a>

## H11 · Apprendimento personale e adattamento

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC11-01 | [C11-01](11-stime.md#c11-01) | Sessione futura di 60 minuti senza avvio. | Nessun minuto eseguito dedotto dall’agenda. |
| AC11-02 | [C11-01](11-stime.md#c11-01) | Sessione principale di 60 minuti con due figlie contenute di 20 minuti. | Per tempo personale complessivo senza pause restano 60 minuti. Misure per figlia disponibili separatamente. |
| AC11-03 | [C11-01](11-stime.md#c11-01) | Attività marcata non svolta con tre figlie aggiornate a cascata. | Un’unica decisione sulla principale. Nessuna sequenza di quattro rifiuti indipendenti. |
| AC11-04 | [C11-01](11-stime.md#c11-01) | Registrazione di zero, attività da verificare e non svolta nella stessa settimana. | Tre stati distinguibili. Per ogni misura verificare la regola di inclusione prima di aggregare. |
| AC11-05 | [C11-02](11-stime.md#c11-02) | Mattina occupata in tutte e dieci le proposte serali. | Nessun confronto serata contro mattina. E1 può riportare le esecuzioni note. |
| AC11-06 | [C11-02](11-stime.md#c11-02) | Tre opzioni praticabili, solo due presentate. La persona sceglie la seconda. | Confronto possibile solo entro le due opzioni davvero presentate e ancora comparabili. |
| AC11-07 | [C11-02](11-stime.md#c11-02) | La card è stata generata, il dispositivo era offline. | Nessuna esposizione o preferenza dedotta dalla pubblicazione. |
| AC11-08 | [C11-02](11-stime.md#c11-02) | Una scelta appare su due dispositivi, segue una correzione prima dell’adozione. | Una decisione logica con revisione finale. Nessun raddoppio di evidenza. |
| AC11-09 | [C11-02](11-stime.md#c11-02) | La persona seleziona un’opzione rimasta unica dopo un cambio del calendario. | Escludere la vittoria sulla vecchia alternativa. Conservare solo i fatti consentiti. |
| AC11-10 | [C11-03](11-stime.md#c11-03) | Nuova persona senza storico, durata esplicita e ambito chiaro. | E0 operativo. Nessuna richiesta di storico per formulare la proposta. |
| AC11-11 | [C11-03](11-stime.md#c11-03) | Cinque durate 30, 35, 40, 50, 60 su otto occasioni, una non svolta e due mancanti. | Mediana delle complete 40, sei stati risolti, completamenti possibili da cinque a sette. |
| AC11-12 | [C11-03](11-stime.md#c11-03) | Sono note quattro sessioni svolte ma manca il totale delle occasioni eleggibili. | Descrivere le quattro registrazioni. Non mostrare un tasso di completamento. |
| AC11-13 | [C11-04](11-stime.md#c11-04) | Tutti i confronti favoriscono la prima proposta, mai mostrata in seconda posizione. | Se posizione e fascia sono inseparabili, ordine neutro. Nessuna preferenza dichiarata aggiunta. |
| AC11-14 | [C11-04](11-stime.md#c11-04) | Un’opzione appresa richiede una modifica in più contro una priorità esplicita. | Escludere E2 dal confronto tra classi di costo diverse. |
| AC11-15 | [C11-04](11-stime.md#c11-04) | Tre confronti formano un ciclo A su B, B su C, C su A. | Nessun ordinamento a coppie incoerente. Ripristinare la base neutra. |
| AC11-16 | [C11-05](11-stime.md#c11-05) | Una correzione sposta una sessione alla settimana precedente. | Ricalcolare entrambe le finestre interessate e le relative proposte dipendenti. |
| AC11-17 | [C11-05](11-stime.md#c11-05) | Cambio dichiarato di orario lavorativo dal primo del mese. | Il regime precedente resta separato. E2 neutro nel nuovo contesto se mancano confronti. |
| AC11-18 | [C11-05](11-stime.md#c11-05) | Una deduzione è respinta mentre il worker ricalcola l’ordine. | Il risultato tardivo non modifica la graduatoria né le proposte della stessa base. |
| AC11-19 | [C11-06](11-stime.md#c11-06) | Acquisto di una fotocamera regalo seguito da visite suggerite da Dante. | Nessun interesse personale certo o segnalazione spontanea sulla sola catena generata. |
| AC11-20 | [C11-06](11-stime.md#c11-06) | Nello storico una politica non ha mai offerto l'alternativa B. | Nessuna stima causale del vantaggio di B da quei dati. Annotare assenza di confronto. |

<a id="ac12"></a>

## H12 · Decisioni, criteri e risultati

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC12-01 | [C12-01](12-criteri.md#c12-01) | Obiettivo settimanale di 120 e 40 minuti già validati. | Residuo 80 per raggiungere 120. Per 120 aggiuntivi mantenere 120. Chiarire se il significato resta ambiguo e decisivo. |
| AC12-02 | [C12-01](12-criteri.md#c12-01) | Sessione presente nell’importazione e nel timer con medesima identità attestata. | Un solo contributo sullo stesso criterio. Nessun accorpamento automatico per sola somiglianza. |
| AC12-03 | [C12-01](12-criteri.md#c12-01) | L’obiettivo è stato modificato a metà mese con effetto dal mese successivo. | Confronto storico sulla revisione applicabile. Mostrare una simulazione separata se si applica il nuovo criterio al passato. |
| AC12-04 | [C12-01](12-criteri.md#c12-01) | Una stessa corsa soddisfa due obiettivi e dura 30 minuti. | Contributi distinti se ammessi, tempo personale complessivo 30 minuti. |
| AC12-05 | [C12-02](12-criteri.md#c12-02) | Letture cumulative 40, 60 e 75, con base iniziale certa di zero. | Totale 75 e incrementi 40, 20, 15. Se il contatore si azzera, applicare la regola di ripartenza prima di sommare. |
| AC12-06 | [C12-02](12-criteri.md#c12-02) | Sei sedute la prima settimana e nessuna la seconda su un obiettivo di tre in ciascuna. | Una sola finestra riuscita su due. Il totale aggregato non chiude l’obiettivo. |
| AC12-07 | [C12-02](12-criteri.md#c12-02) | Tre osservazioni entro soglia, intervalli intermedi privi di misure. | Nessuna attestazione di mantenimento continuo senza regola che lo consenta. |
| AC12-08 | [C12-02](12-criteri.md#c12-02) | Tutti gli esercizi facoltativi eseguiti ma manca la prova obbligatoria. | Il prerequisito rimane aperto, nessuna promozione automatica. |
| AC12-09 | [C12-02](12-criteri.md#c12-02) | Aumento delle ore e seconda prova in lingua di difficoltà diversa. | Riportare l’aumento del tempo, evitare conclusioni non comparabili sul livello. |
| AC12-10 | [C12-03](12-criteri.md#c12-03) | Otto occasioni, sei positive, una negativa e una ignota. Servono almeno sei. | Soglia raggiunta. Nessun chiarimento superfluo sull’ultima occasione. |
| AC12-11 | [C12-03](12-criteri.md#c12-03) | Stessa base con soglia sette e attestazione richiesta alla scuola. | Esito indeterminato. Una dichiarazione personale non sostituisce la fonte richiesta. |
| AC12-12 | [C12-03](12-criteri.md#c12-03) | Stessa base conclusa, soglia otto e nessun recupero ammesso. | Soglia impossibile in quella finestra. Il solo mancante non può cambiare l’esito. |
| AC12-13 | [C12-03](12-criteri.md#c12-03) | Valori possibili solo 2 e 4. La soglia esatta è 3. | Con i soli estremi non attestare fattibilità. Con l’insieme discreto noto escluderla. |
| AC12-14 | [C12-04](12-criteri.md#c12-04) | Ritorna un piano valido calcolato prima della correzione della durata. | Scartare il riuso della parte invalidata e riaprire la pianificazione entro budget. |
| AC12-15 | [C12-04](12-criteri.md#c12-04) | Il piano ridotto occupa meno tempo ma copre soltanto 100 dei 120 minuti. | Indicare il residuo. Non classificarlo equivalente a un piano completo. |
| AC12-16 | [C12-05](12-criteri.md#c12-05) | A richiede 140 minuti e una sera, B 150 e zero sere. | Con precedenza alla sera libera preferire B. Se conta solo tempo occupato preferire A. |
| AC12-17 | [C12-05](12-criteri.md#c12-05) | Una terza alternativa irrilevante altera massimo e minimo del campione. | Le ancore già definite per i costi di A e B non vengono ricalibrate sul nuovo elenco. |
| AC12-18 | [C12-05](12-criteri.md#c12-05) | Due alternative con costi incerti sovrapposti senza prevalenza certa. | Conservare il compromesso. Nessuna eliminazione per sola stima puntuale. |
| AC12-19 | [C12-06](12-criteri.md#c12-06) | «La seconda ma venerdì» dopo riordinamento della lista. | Risoluzione sulla vista mostrata. Nuova variante verificata senza applicare la vecchia conferma. |
| AC12-20 | [C12-06](12-criteri.md#c12-06) | Dopo una rettifica la proposta è divenuta sfavorevole ma il piano era adottato. | Aggiornare la valutazione nei limiti del mandato. Nessuna modifica automatica del piano. |

<a id="ac13"></a>

## H13 · Pianificazione e ripianificazione

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC13-01 | [C13-01](13-piani.md#c13-01) | Un’attività è bloccata dalla persona e una congelata solo per accelerare la ricerca. | Solo la seconda può essere riaperta durante l’espansione. Conservare il motivo di ogni blocco. |
| AC13-02 | [C13-01](13-piani.md#c13-01) | Nessuna soluzione sulla griglia a 15 minuti, esiste una partenza consentita alle 10.07. | Fallimento limitato alla griglia. Il caso reale non è impossibile. |
| AC13-03 | [C13-01](13-piani.md#c13-01) | Il problema rilassato, comprendente tutte le soluzioni reali, è provato impossibile. | È ammessa la negazione per l’originale con prova del contenimento e delle premesse. |
| AC13-04 | [C13-02](13-piani.md#c13-02) | Un impegno della sera precedente si estende oltre l'inizio della giornata. | Sottrarre anche la porzione del giorno corrente e l’eventuale riposo. |
| AC13-05 | [C13-02](13-piani.md#c13-02) | Partenza e arrivo hanno fusi diversi e la proposta attraversa il cambio dell'ora. | Verificare estremi assoluti e classificazione civile. Ambiguità decisiva sospende l'effetto. |
| AC13-06 | [C13-02](13-piani.md#c13-02) | Due blocchi si toccano alle 17 ma servono 15 minuti tra le sedi. | Nessuna sovrapposizione diretta, sequenza comunque incompatibile. |
| AC13-07 | [C13-02](13-piani.md#c13-02) | Un evento tutto il giorno è marcato non bloccante dal dominio. | Non sottrarre automaticamente 24 ore. Rispettare la politica di disponibilità applicabile. |
| AC13-08 | [C13-03](13-piani.md#c13-03) | Quattro finestre da 70, 70, 50 e 40. Vietata la prima perché serale. | Tre sedute necessarie per 120 attivi. Con 50, 40, 30 il picco minimo è 50. |
| AC13-09 | [C13-03](13-piani.md#c13-03) | Sulle ultime tre finestre la preparazione sale a 15. | Capacità 55, 35, 0. Solo con cinque minuti in più sull’ultima, a parità di tutto il resto, diventa possibile 55, 35, 30. |
| AC13-10 | [C13-03](13-piani.md#c13-03) | Metodo alternativo richiede esattamente due sedute da 60 e la sera è vietata. | Escludere la soluzione in tre blocchi. Dichiarare incompatibilità nel perimetro chiuso. |
| AC13-11 | [C13-03](13-piani.md#c13-03) | Un compito opzionale viene omesso ma lascia attiva una preparazione o una precedenza priva di causa. | Il verificatore rileva il vincolo fantasma o l’occupazione errata. Riesaminare il compilatore. |
| AC13-12 | [C13-04](13-piani.md#c13-04) | Un vincolo di carico condiviso collega due settimane e il piano locale fallisce. | Riaprire la dipendenza se ammesso o dichiarare il limite. Nessuna impossibilità globale dal sottoinsieme. |
| AC13-13 | [C13-04](13-piani.md#c13-04) | Primo obiettivo provato, secondo ancora FEASIBLE al termine. | Dichiarare solo il livello provato. Anteprima verificata se ammessa, nessuna ottimalità complessiva. |
| AC13-14 | [C13-04](13-piani.md#c13-04) | Due piani con lo stesso punteggio ma differenti giorni liberi. | Mantenere la diversità se rilevante per la scelta. Non eliminare per sola uguaglianza del punteggio. |
| AC13-15 | [C13-05](13-piani.md#c13-05) | Nessun piano a calendario fermo, ma esistono alternative muovendo X oppure Y. | Dimostrata la necessità di un cambiamento se la ricerca è completa. Nessuna necessità specifica di X. |
| AC13-16 | [C13-05](13-piani.md#c13-05) | X è indispensabile ma ammette due orari alternativi. | Non dichiarare necessario uno specifico orario. Sottoporre solo la trasformazione consentita. |
| AC13-17 | [C13-05](13-piani.md#c13-05) | Il viaggio domenicale scende da 40 a 25 minuti, prossimo impegno dopo 30. | Restano cinque minuti. Con margine obbligatorio di dieci la soluzione resta esclusa. |
| AC13-18 | [C13-06](13-piani.md#c13-06) | Una sessione viene registrata mentre si calcola una modifica a questa istanza e successive. | Rileggere protezioni, sostituzioni e lavoro residuo. Nessuna sovrascrittura della registrazione. |
| AC13-19 | [C13-06](13-piani.md#c13-06) | Esistono occorrenze future oltre la finestra materializzata. | Nessuna garanzia di compatibilità sull’intera serie senza prova ulteriore. |
| AC13-20 | [C13-07](13-piani.md#c13-07) | Riparazione e modello congiunto esauriscono il budget senza soluzione verificata. | Due risultati inconclusi nel confronto. Nessun doppio voto per l’impossibilità. |

<a id="ac14"></a>

## H14 · Proattività e attenzione

| ID | Contratto | Condizione o variazione | Esito osservabile richiesto |
|---|---|---|---|
| AC14-01 | [C14-01](14-contatto.md#c14-01) | «Dimmi alla prossima apertura» e nessuna visita per tre giorni. | Nessun obbligo retroattivo per opportunità transitorie. Riesaminare il residuo alla visita. |
| AC14-02 | [C14-01](14-contatto.md#c14-01) | La finestra si libera e si rioccupa fra due controlli di stato. | Non dichiarare di avere osservato tutte le transizioni. Nessun avviso basato su stato passato non più valido. |
| AC14-03 | [C14-01](14-contatto.md#c14-01) | Due campioni veri distano dieci minuti, ma manca la storia intermedia. | Nessuna attestazione di continuità per dieci minuti. |
| AC14-04 | [C14-02](14-contatto.md#c14-02) | Il titolo del corso viene corretto senza conseguenze su orari o metodo. | Stessa occasione, nessuna nuova interruzione. |
| AC14-05 | [C14-02](14-contatto.md#c14-02) | Lo stesso corso appare su due cataloghi e sul futuro avatar. | Riconciliare la stessa opportunità o sospendere le uscite concorrenti. Nessuna seconda interruzione implicita. |
| AC14-06 | [C14-02](14-contatto.md#c14-02) | Cambio di termine dopo rimozione della card già pubblicata. | La ricevuta continua a consumare il limite. Nessun riarmo dell’avviso unico. |
| AC14-07 | [C14-03](14-contatto.md#c14-03) | L’espressione «se cambia qualcosa» non precisa la novità che conta. | Rispondere al piano immediato. Chiarire la condizione prima di accettare il monitoraggio. |
| AC14-08 | [C14-03](14-contatto.md#c14-03) | All'ammissione sono già possibili due sedute diurne. | Mostrare il risultato corrente. Nessuna promessa di osservare un ritorno non definito. |
| AC14-09 | [C14-03](14-contatto.md#c14-03) | Sabato passa da 50 a 70 minuti. La nuova disponibilità e il venerdì sono confermati prima del termine. | Una sola card sul mandato accettato, due sedute da 60 attivi e 10 di preparazione ciascuna. Agenda invariata. |
| AC14-10 | [C14-04](14-contatto.md#c14-04) | Dopo attesa sul blocco l'orologio segna esattamente il termine esclusivo. | Nessuna pubblicazione tardiva. Non usare l'orario d’inizio transazione. |
| AC14-11 | [C14-04](14-contatto.md#c14-04) | Una fascia di silenzio attraversa la mezzanotte e termina dopo la fine dell’utilità. | Nessun recupero tardivo dell’interruzione. Gestire in ammissione l’eventuale promessa incompatibile. |
| AC14-12 | [C14-04](14-contatto.md#c14-04) | Alle 09.20 restano 300 secondi per la visibilità e 90 sono già assorbiti da altre fasi. | Un intervallo massimo fra letture di 300 secondi è insufficiente per quella garanzia. |
| AC14-13 | [C14-05](14-contatto.md#c14-05) | Due worker tentano l’ultima interruzione disponibile per la medesima persona. | Una sola prenotazione valida. L’altra iniziativa viene rivalutata o rinviata. |
| AC14-14 | [C14-05](14-contatto.md#c14-05) | Quota delle iniziative facoltative esaurita prima di un avviso privato concordato. | La quota facoltativa non impedisce la card prevista dal mandato ancora valido. |
| AC14-15 | [C14-05](14-contatto.md#c14-05) | Uscita dalla modalità concentrazione con cinque opportunità di cui tre scadute. | Scartare le tre, rivalutare le altre e accorpare dove utile. Nessun invio in blocco. |
| AC14-16 | [C14-06](14-contatto.md#c14-06) | Stop e pubblicazione competono sullo stesso incarico. | Un solo ordine osservabile. Stop vincente impedisce il commit della card. Pubblicazione vincente resta dichiarata. |
| AC14-17 | [C14-06](14-contatto.md#c14-06) | Il provider perde la risposta dopo possibile accettazione e non offre deduplica. | Esito ignoto, nessuna nuova emissione automatica su altro canale o dispositivo. |
| AC14-18 | [C14-06](14-contatto.md#c14-06) | Il sabato si rioccupa dopo pubblicazione ma prima dell'apertura. | Ritirare la proposta non più valida o indicarne il superamento. Nessuna adozione né nuova emissione unica. |
| AC14-19 | [C14-07](14-contatto.md#c14-07) | Cancellazione chat con mandato autonomo ancora valido e fonte operativa indipendente. | Mandato gestibile fuori dalla chat. Se invece manca una premessa necessaria, bloccare il passaggio dipendente. |
| AC14-20 | [C14-07](14-contatto.md#c14-07) | L’utente ignora una card, poi disabilita il tema da un altro dispositivo. | Il primo fatto non indica disinteresse. Il secondo blocca anche le occasioni accodate per quel tema. |
