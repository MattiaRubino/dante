# Dante · Mondi · Studio 02.5
## Strumenti comuni, composizione manuale e collegamenti alla Timeline

23 dicembre 2026 · Proposta di prodotto da discutere · Riferimento GitHub `codex/phase-2-ai` a `4abf964269d9051a7fb525fca80163b78e386e8d`

**Decisione proposta.** Conservare nove strumenti riconoscibili. Dare a Checklist, Scheda e Programma il comando «Pianifica» quando esiste un contenuto pronto. Dal Percorso si può pianificare una singola azione esplicita con lo stesso editor. Tutti gli altri strumenti possono offrire dati, leggere risultati o restare nel Mondo. Nessuna nuova tipologia di attività o evento.

La matrice allegata descrive le 54 voci una per una, con impostazione, dati, vista, collegamenti e motivo della scelta. L’analisi parte dal catalogo 02.4, dai 32 scenari storici e dalle due prove aggiuntive, dieta e corsa condivisa. Sono simulazioni di prodotto. Mancano ancora prove con utenti, verifiche di esecuzione su Dante e stime di sviluppo. Tutti i flussi qui proposti funzionano manualmente. Nessuna dipendenza da chat, integrazioni esterne o pannelli aggiuntivi nella Home.

## 1. Criterio di accorpamento

Per ogni voce abbiamo considerato cosa nasce al primo salvataggio, cosa cambia al secondo, quale errore sarebbe difficile da correggere, chi conserva il dato e cosa si vede nella Timeline. Cambiare titolo, unità, ordine o visualizzazione giustifica di solito una configurazione pronta. Cambiare il significato della seconda registrazione richiede una regola propria.

| Primo gesto | Secondo gesto | Risultato giusto | Conseguenza |
|---|---|---|---|
| Ho seminato pomodori | Semino ancora | Due fatti anche nello stesso giorno | Registro |
| Sono a pagina 40 | Sono a pagina 80 | Ultima posizione 80 | Misura assoluta |
| Leggo 40 pagine | Leggo altre 80 pagine | Totale 120 | Misura incrementale |
| Possiedo 8 filtri | Ne conto 6 | Ultima disponibilità 6, causa ignota | Misura semplice |
| Ho 8 filtri | Ne utilizzo 2 | Giacenza 6 e consumo documentato | Movimenti |
| Aggiungo un libro | Lo termino | Stesso libro con stato diverso | Raccolta |
| Preparo la valigia | Riparto la settimana dopo | Stesse righe, spunte nuove | Checklist |
| Prescrivo 80 g nella ricetta | Oggi ne uso 90 | Piano 80, esecuzione 90 | Scheda |

L’utente può cercare «Diario» e aprire direttamente la scrittura. Non deve sapere che è una configurazione del Registro. Lo stesso vale per Inventario, Bacheca e Piano alimentare. La classificazione guida la progettazione.

## 2. Cosa resta delle 54 voci

| Esito | Quantità | Identificativi del catalogo 02.4 |
|---|---:|---|
| Strumenti | 9 | 01, 03, 10, 11, 19, 28, 37, 39, 40 |
| Configurazioni pronte, anche di più strumenti | 19 | 02, 04–08, 12–17, 20, 29–30, 34, 36, 38, 41 |
| Componenti e azioni nel contesto | 10 | 21–27, 31–32, 35 |
| Viste | 10 | 33, 46–54 |
| Comandi temporali nativi | 4 | 09, 42–44 |
| Da rinviare | 2 | 18, 45 |

I conteggi coincidono con lo 02.4. La novità è la divisione delle responsabilità. Le nove voci non implicano nove sistemi di archiviazione. Un Registro può mostrare risultati già esistenti. Un Obiettivo trasversale richiede lavoro ulteriore rispetto a un obiettivo della singola attività.

### Prova di eliminazione dei nove strumenti

| Voce | Cosa condividere | Cosa si perde accorpandola del tutto | Configurazione minima |
|---|---|---|---|
| Registro | Data, note, riferimenti, cronologia | Un fatto libero non richiede una grandezza numerica | Titolo, prima voce |
| Misura | Storico del Registro e grafici | Senza distinguere valore e incremento il totale può essere errato | Nome, unità, esempio di inserimento |
| Raccolta | Scheda del singolo elemento | Senza identità stabile si ricrea lo stesso oggetto a ogni uso | Nome e primo elemento |
| Checklist | Righe delle Schede | Ogni utilizzo deve avere spunte proprie e poter partire con una riga di testo | Titolo e righe |
| Scheda | Testo, righe, misure e riferimenti | La modifica di oggi rischia di cambiare l’originale | Titolo e primo contenuto |
| Movimenti | Registro, unità, risorse | Perdita della distinzione tra spesa, trasferimento e rettifica | Nome e unità. Base facoltativa |
| Programma | Contenuti esistenti e Crea avanzata | Una serie temporale non descrive da sola la rotazione dei contenuti | Primo giorno o fase e prima voce |
| Percorso | Tappe, liste e funzioni di Piano da verificare | Si perde l’avanzamento senza date, indipendente dalle ore | Prima tappa e criterio di completamento |
| Obiettivo | Esiti e misure già registrati | Un risultato da raggiungere può esistere senza tappe o programma | Fonte, criterio e periodo se pertinente |

**Due esperimenti di riduzione.** Provare Misura come ingresso rapido del Registro e Checklist come ingresso rapido della Scheda. Anche se la parte interna si riduce da nove a sette famiglie, conservare le scorciatoie finché «Registra peso» e «Scrivi lista» risultano più facili da trovare. Nessun vantaggio a ridurre ancora il numero se si costringe l’utente a progettare un modulo.

## 3. Catalogo e composizione

Proverei cinque sezioni nella tendina, con ricerca anche per nomi quotidiani. «Registrare» contiene Registro, Misura e Movimenti. «Organizzare» contiene Raccolta e Checklist. «Preparare» contiene Scheda e Programma. «Avanzare» contiene Percorso e Obiettivo. «Mostrare dati» offre le viste. Template e strumenti recenti sono accessi rapidi.

1. Un clic inserisce una bozza direttamente nello spazio del Mondo. Se è disponibile una fonte pertinente si può scegliere «Usa esistente». Creare una fonte rimane possibile.
2. Il primo pannello mostra i campi indispensabili. Per Misura si sceglie fra esempi concreti come «Sono a pagina 80» e «Ho letto altre 10 pagine». La seconda scelta viene chiesta solo quando il significato è ambiguo.
3. «Conferma strumento» prepara l’anteprima. «Salva bozza» conserva lo stato parziale. Nessuna di queste azioni aggiunge impegni.
4. «Attiva Mondo» riepiloga gli effetti temporali richiesti. Si può attivare il Mondo senza pubblicare la pianificazione. In un Mondo già attivo, «Applica modifiche» mostra solo le differenze.
5. Nell’uso quotidiano rimangono in primo piano i gesti ricorrenti. Impostazioni e disposizione sono recuperabili da «Modifica Mondo». Una vista rimossa lascia intatta la fonte.

### Regole di composizione da provare

- Nel Programma ogni voce accetta un titolo libero, una Scheda o una Checklist. Per un pranzo veloce basta «Panino». L’utente può arricchirlo successivamente senza ricreare la settimana.
- Una Scheda ospita sezioni, testo, quantità, righe ripetibili, alternative, allegati e riferimenti. Una sezione dedicata a un piatto può riusare una ricetta. Per strutture più profonde aprire il riferimento in dettaglio. Vietare cicli di inclusione.
- La Raccolta conserva elementi riutilizzabili. Scegliere «Collega» per condividere un oggetto, «Duplica» per iniziare una variante indipendente, «Usa oggi» per registrare una singola esecuzione.
- Un Percorso ordina tappe. Una tappa può contenere azioni già pianificate o da pianificare. Lo spostamento di una data non annulla una tappa completata.
- Una vista parte da una fonte e propone soltanto rappresentazioni pertinenti. Una Misura offre ultimo valore, storico e andamento. Una Raccolta con stati offre bacheca, elenco e tabella. Una galleria richiede immagini. Evitare grafici vuoti preimpostati per ogni Mondo.
- I collegamenti si scelgono da elenchi leggibili come «Peso corporeo» o «Distanza effettiva della corsa». Nessun diagramma da costruire e nessuna formula richiesta.

### Due livelli di template

| Livello | Cosa prepara | Esempio |
|---|---|---|
| Strumento | Impostazioni, componenti interni, presentazione e azioni | «Scheda allenamento» offre esercizi e serie ripetibili |
| Mondo | Più strumenti indipendenti, collegamenti, viste e disposizione | «Palestra» include raccolta esercizi, programma, schede, registrazioni e grafici |

Una configurazione composta come Inventario può apparire con un solo ingresso se le risorse e i movimenti si gestiscono insieme. Se aggiunge strumenti autonomi o scrive su fonti esterne alla scheda, mostrarli nell’anteprima. Duplicare un template crea una struttura indipendente senza dati personali, risultati, collegamenti privati o impegni già pubblicati. Ricollegare una fonte condivisa richiede una scelta visibile. Aggiornare un template non modifica i Mondi già creati.

## 4. Il confine con la Timeline

| Strumento | Avvia la creazione | Che cosa espone | Cosa può ricevere |
|---|---|---|---|
| Registro | No | Campi pertinenti | Una voce datata esplicita |
| Misura | No | Ultimo valore se utile | Valore, salvo risultato equivalente esistente |
| Raccolta | No | Elemento selezionato | Apertura della scheda originale per eventuali modifiche |
| Checklist | Attività | Righe pertinenti | Spunte dell’esecuzione |
| Scheda | Attività o Evento | Dettaglio, materiali e opzioni | Variazioni confermate e risultati specifici |
| Movimenti | No | Importo o risorsa pertinente | Movimento confermato, mai dedotto dal tempo |
| Programma | Attività o Evento per voce | Contenuto assegnato alla data | Stato della voce e rimando ai risultati |
| Percorso | Delega l’azione scelta | Tappa e criterio | Avanzamento confermato secondo criterio |
| Obiettivo | No | Criterio o riepilogo | Legge la fonte selezionata |

«No» riguarda la generazione di un impegno con contenuto. Rimane possibile aprire Crea avanzata dal Mondo per un impegno normale. Una Checklist può anche partecipare a un Evento generato da un Programma, per esempio una partenza. Uno strumento che partecipa non avvia a sua volta la produzione di impegni.

### Tre situazioni nell’Inspector

| Origine | Indicazione del Mondo | Sezione operativa |
|---|---|---|
| Attività o Evento ordinario | Assente | Assente |
| Impegno associato manualmente a uno o più Mondi | Collegamenti diretti separati dalla Life Area | Assente anche se i dati alimentano statistiche |
| Impegno generato con contenuto | Mondo di origine e altri collegamenti | Solo il contenuto assegnato a questa occorrenza |

Proposta iniziale di un solo strumento responsabile della generazione per ogni impegno, con più contributi selezionati nel Mondo. Più Mondi possono leggere il medesimo risultato. L’appartenenza non dà automaticamente accesso a tutti i campi o documenti. Se uno dei Mondi viene scollegato, verificare quali viste dipendono da quella fonte.

Nell’Inspector mostrare una sintesi e l’azione principale. Una scheda lunga apre il dettaglio operativo. Consentire correzioni dell’esecuzione e il collegamento «Apri nel Mondo». La composizione, i campi aggiuntivi e le regole del programma rimangono nel Mondo. Nessun catalogo strumenti in Crea avanzata e nessun aggancio retroattivo del piano a una serie ordinaria nella prima proposta.

### Chi decide cosa

| Operazione | Sede principale | Effetto |
|---|---|---|
| Cambiare titolo, orario, ricorrenza, promemoria | Editor temporale esistente | Rispettare ambito, vincoli e fatti già registrati |
| Cambiare ricetta, esercizi, alternative o rotazione | Mondo | Anteprima delle voci future interessate |
| Modificare la porzione prevista solo oggi | Dettaglio della singola occorrenza | Eccezione al piano, da distinguere dal consumo reale |
| Registrare cosa ho mangiato | Mondo o dettaglio temporale | Una sola registrazione raggiungibile da entrambi |
| Correggere durata, partecipazione o esito obiettivo nativo | Comando nativo aperto dalla relativa fonte | Ricalcolo delle viste dipendenti |
| Cambiare un grafico | Mondo | Nessuna modifica ai fatti né alla pianificazione |

La singola esecuzione può avere tre valori. Esempio di piano da 80 g, previsione corretta stamattina a 90 g, consumo reale 75 g. Mostrare normalmente previsto ed effettivo, conservando la modifica del previsto nel dettaglio. Una modifica alla definizione dello strumento non deve rendere il passato illeggibile.

## 5. Simulazioni manuali

### A. Piano alimentare costruito da zero

1. Creare Alimentazione, aggiungere Programma e scegliere «Ciclo di due settimane». Aggiungere Colazione, Pranzo e Cena. Copiare il lunedì e modificare solo i pasti diversi. Nessun obbligo di creare un ricettario.
2. Per il pranzo di lunedì scegliere «Aggiungi dettagli». Preparare una sezione Primo con pasta 80 g e pomodoro 100 g, una sezione Contorno con insalata e un’alternativa. «Salva anche nelle ricette» è facoltativo.
3. «Pianifica» presenta tre righe con giorni, orari e scelta di inclusione. Impostare colazione 08:00, pranzo 13:00, cena 20:00. Crea avanzata gestisce le opzioni temporali più profonde. Controllare i primi giorni e le eccezioni prima di confermare.
4. Su quattro settimane complete di sette giorni il risultato atteso è 84 pasti pianificati se tutti inclusi, 56 se si esclude la colazione. Sono conteggi delle occorrenze attese. Il numero di serie tecniche e la materializzazione dipendono dal motore esistente. Se esiste già un pranzo alle 13, evidenziare la sovrapposizione e offrire esclusione, modifica dell’orario o conferma esplicita di entrambi.
5. Il pranzo mostra i piatti previsti. «Come previsto» registra il consumo solo se l’utente sceglie di tracciarlo. «Ho cambiato qualcosa» permette di variare quantità o sostituire un piatto. Senza monitoraggio resta un contenuto da consultare. Saltato, non registrato e quantità zero sono distinti.
6. Spostare il pranzo di lunedì a martedì conserva il menu originario. L’altro pranzo di martedì rimane distinto. «Scambia menu» sarebbe un comando esplicito separato. Per un ciclo settimanale il lunedì saltato non anticipa i menu successivi.

**Dove serve una regola comune.** All’assegnazione conservare la voce originaria, il posto nel ciclo e la versione del contenuto. L’orario corrente da solo non identifica il pasto. Consentire più serie con contenuti variabili senza replicare il calendario nel Mondo. Per la prima prova limitarsi a cicli ancorati al calendario e date puntuali. Una progressione che avanza solo dopo l’esecuzione richiede una regola distinta.

### B. Palestra da template di Mondo

Aprire Palestra, togliere il monitoraggio peso e mantenere il Programma A/B. Scegliere una Scheda con tre esercizi. Aggiungere la fatica percepita fra le registrazioni facoltative. Pianificare due allenamenti. Nell’attività cambiare soltanto la seconda serie da 10 a 8 ripetizioni. Il cronometro conserva il tempo reale. Le ripetizioni hanno righe proprie e non generano Sessioni interne. L’allenamento seguente riparte da 10. Se si riattiva il peso, scegliere la Misura già esistente in Salute prima di proporre una nuova fonte.

### C. Fotografia da template di strumento

Aprire Fotografia, scegliere Checklist → Corredo. Aggiungere la fotocamera da una Raccolta esistente e scrivere due righe libere. Pianificare «Prepara lo zaino» per venerdì. Nessun Programma necessario. Creare una seconda uscita, verificare che la prima abbia ancora le sue spunte e che l’oggetto condiviso sia lo stesso. Se il lavoro è già parte di un itinerario, la checklist partecipa alla relativa voce senza creare una seconda attività.

### D. Inglese e certificazione

Creare un Percorso di tre tappe, due senza data. Dalla prima tappa pianificare una singola azione di studio con Crea avanzata. Una lezione organizzata alle 15 è un Evento, la pratica individuale è un’Attività. Una Scheda può mostrare i materiali di entrambe. Il monte ore di pratica viene dalle sessioni pertinenti. Completare il primo modulo non assegna la certificazione. Se servono solo ore e distanza dal traguardo bastano fonte e Obiettivo.

### E. Orto, peso e spese senza calendario

Aprire Registro → Semine e scrivere «Pomodori». La data è proposta. Aggiungere il terreno alla seconda voce senza richiedere la correzione della prima. Per il peso scegliere Misura → kg. Per un’uscita scegliere Movimenti → euro. Nessuna di queste operazioni crea attività. Nel caso di frequenza desiderata, distinguere «voglio misurarmi spesso» da «voglio occupare tempo in agenda». Un promemoria autonomo collegato alla misura resta da verificare separatamente.

### F. Corsa condivisa e sola lettura

Creare l’attività con obiettivo 3 km direttamente dalla Timeline. Selezionarla come fonte nei Mondi Sport e Preparazione gara. Registrare 3,5 km e correggere a 3,2. Entrambi leggono 3,2, il totale unificato conta la stessa prestazione una volta. Una seconda corsa nello stesso giorno conta separatamente. La deduplicazione usa l’identità della prestazione, mai la somiglianza fra titolo, giorno o valore. Per una corsa senza attività creare una registrazione libera. Se in seguito si vuole riconciliare il doppione, occorre una scelta esplicita.

### G. Viaggio con impegni misti

Nel Programma creare Volo come Evento, Preparare valigia come Attività e Idee per ristoranti come contenuto libero. L’anteprima mostra due impegni. Il volo espone carta d’imbarco e itinerario, senza sessioni di attività. La lista rimane nel Mondo anche se non si pianifica nulla. Questo caso giustifica la scelta per singola voce e la possibilità di attivare un Mondo senza pubblicare l’intero programma.

## 6. Modifiche e prove che possono smentire la proposta

| Prova | Risultato da esigere |
|---|---|
| Aprire anteprima, tornare indietro, annullare | Nessun nuovo impegno e nessuna registrazione effettiva |
| Confermare due volte o riprovare dopo errore | Nessun duplicato. Se una parte è già riuscita, mostrare cosa manca e riprovare solo quella |
| Cancellare una sola occorrenza dal calendario | Non ricrearla alla successiva sincronizzazione. Rispettare l’eccezione della serie |
| Cambiare programma da una data | Elencare futuro interessato, eccezioni locali e voci protette. Non sovrascrivere una modifica manuale in silenzio |
| Cambiare la data di inizio di un ciclo | Mostrare se si conserva il posto della rotazione o si riparte. Richiedere scelta in caso di ambiguità |
| Riprendere dopo il limite di materializzazione o cambio d’ora | Stessa fase del ciclo e orario locale coerente con le regole temporali. Nessun secondo conteggio dei giorni |
| Fermare una Sessione o chiudere una scheda | Nessuna conferma implicita di pasto, presenza, obiettivo o completamento |
| Correggere una misura in un altro Mondo | Cambia la stessa registrazione. Grafici e confronti si aggiornano |
| Rimuovere una vista o scollegare un Mondo secondario | Nessuna cancellazione della fonte condivisa |
| Archiviare il Mondo che genera la serie | Esporre gli impegni futuri. Consentire mantenimento senza nuove generazioni o arresto futuro con anteprima. Conservare una versione consultabile dove necessario |
| Eliminare definitivamente una serie con dati registrati | Usare l’anteprima distruttiva nativa e verificare i riferimenti dei Mondi. Evitare sia cancellazioni accidentali sia copie orfane di dati che l’utente ha deciso di eliminare |
| Cambiare kg in km su una fonte popolata | Richiedere una nuova misura. Conversioni automatiche solo tra unità compatibili |

L’archiviazione va distinta dalla cancellazione definitiva. Il contratto attuale di Dante contempla eliminazioni estese anche a sessioni e obiettivi della serie. La conservazione del passato proposta per le normali modifiche non può diventare una promessa di conservazione dopo un’eliminazione esplicita.

## 7. Compatibilità con Dante

Lettura mirata di codice e documenti alla revisione indicata. I riferimenti sono fissati a quel commit. Un concetto di dominio accettato non certifica che l’editor o le API siano pronti.

| Evidenza | Riuso plausibile | Lavoro ancora da dimostrare |
|---|---|---|
| [Creazione temporale](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/apps/web/src/features/temporal-create/application/temporal-create-b14-runtime.ts) e [registro dei passaggi](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/apps/web/src/features/temporal-create/application/temporal-create-handoff.ts) | Editor, creazione ricorrente e conservazione della bozza | Il passaggio da creazione Timeline a world, program e template risulta deferred in quel registro. La direzione Mondo → Crea avanzata richiede verifica propria, inclusa la creazione multipla |
| [Contratto Sessioni](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/docs/domain/decisions/activity-session-operational-lifecycle-v2.md) e [editor](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/apps/web/src/features/home/ui/timeline/activity-session-recording-editor.tsx) | Tentativi reali, pause, ripresa, retroattività e correzioni | Collegare le sole misure pertinenti distinguendo occorrenza e tentativi multipli |
| [Inspector Attività](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/apps/web/src/features/home/ui/timeline/activity-inspector-actions.tsx) e [Inspector Eventi](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/apps/web/src/features/home/ui/timeline/event-inspector-actions.tsx) | Comandi, obiettivi, serie e agenda degli Eventi | Riferimenti a più Mondi, contenuto operativo condizionale e accesso alla fonte |
| [Persistenza temporale](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/docs/database/timeline-temporal-operational.md) | Correzioni dei risultati e gestione del perimetro di serie | Collegare la revisione del contenuto alla voce nel ciclo, ripetere in sicurezza un salvataggio e gestire riferimenti rimossi |
| [Validazione Registro](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/docs/domain/checkpoints/register-v0-validation.md) e [Observation](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/docs/domain/concepts/observation.md) | Il bisogno di analisi longitudinale è riconosciuto. Le fonti conservano il proprio significato | Evitare una voce universale per qualunque fatto. Identificare i dati liberi che richiedono persistenza nuova |
| [Plan](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/docs/domain/concepts/plan.md) e [Routine](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/docs/domain/concepts/routine.md) | Struttura del piano e comportamento ricorrente sono distinguibili | Verificare tappa per tappa cosa riusa il Percorso. Programma con rotazione dei contenuti da progettare |
| [Stato World Focus](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/docs/frontend/home/world-focus-current-checkpoint.md) e [contratto prodotto](https://github.com/MattiaRubino/dante/blob/4abf964269d9051a7fb525fca80163b78e386e8d/docs/frontend/home/world-focus-product-contract.md) | Le undici famiglie guidano le informazioni mostrate | Il checkpoint documenta un perimetro frontend. Verificare persistenza, versioni e collegamenti reali prima di implementare |

Le undici famiglie restano controlli sul risultato. Orientamento e situazione richiedono un’identità e una sintesi utile. Ripresa, attenzione e prossima azione devono emergere solo se pertinenti. Cambiamenti, confronto e storico richiedono evidenze. Esplorazione e azioni devono riportare alla fonte. La famiglia intelligenza è esclusa dalla prova manuale.

## 8. Cosa potrebbe richiedere strumenti specialistici

Le simulazioni considerate giustificano righe ripetibili per palestra e ingredienti con alternativa per dieta. Non richiedono ancora motori specifici di settore. Un motore di calcolo nutrizionale, la progressione automatica dei carichi, la contabilità completa, il confronto di versioni multimediali o l’ottimizzazione di itinerari avrebbero regole ulteriori. Lasciarli fuori dal primo perimetro. Riaprire la scelta se l’utente deve configurare formule, ripetere dati o costruire una struttura diversa a ogni utilizzo per eseguire un gesto comune.

Due punti tecnici hanno priorità maggiore del numero finale degli strumenti. Primo, dimostrare che una serie può mantenere il contenuto giusto dopo modifiche ed eccezioni. Secondo, verificare che una correzione aggiorni due Mondi senza creare una seconda registrazione.

### Ordine delle prove successive

1. Prototipo manuale di Programma e Scheda su rotazione alimentare di 14 giorni, con un pasto saltato, uno spostato e un’alternativa registrata. Dimostrare anche la versione con soli titoli.
2. Stessa composizione per allenamento con righe ripetibili e una sola modifica locale. Se serve un editor completamente diverso, isolare la singola capacità mancante.
3. Checklist fotografica diretta e viaggio misto per verificare la pianificazione senza Programma e la differenza tra Attività ed Evento.
4. Corsa condivisa e peso senza agenda come controlli contro la duplicazione e la creazione superflua di attività.

Per ogni prova misurare quanti campi vengono riscritti, se l’utente riconosce cosa sta modificando, se sa tornare alla fonte e se sa attivare un Mondo senza riempire il calendario. Criteri minimi proposti per la prima prova sono zero reinserimenti di dati già disponibili, zero effetti prima della conferma e zero cambiamenti involontari al passato.
