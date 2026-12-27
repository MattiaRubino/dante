# 49.5 · Quanti dati servono e quando conviene fermarsi

[Indice](README.md) · [Criteri di validazione](04-validazione.md)

Il numero da stabilire dipende dalla decisione. Scoprire il primo difetto, stimarne la frequenza e addestrare un adattatore richiedono tre disegni differenti. Le quantità seguenti sono ipotesi di pianificazione, senza misure nuove, soglie di rilascio o autorizzazione di spesa.

## 1. Materiale che esiste già e materiale da progettare

- [08](../08-experimentation-plan.md) propone radici T01–T24 in un piano di laboratorio con perimetro proprio. [09](../09-intelligent-orchestration.md) descrive 12 famiglie per cinque formulazioni in due lingue, ossia 120 dialoghi proposti. Prima ricostruire sovrapposizioni e versioni. Non contare proposte come file disponibili o dialoghi indipendenti.
- [10](../10-fine-tuning-distillation-synthetic-data.md) discute l'autorizzazione, la provenienza e la specializzazione. Proteggere il materiale destinato alla valutazione anche dalla generazione di parafrasi per il training. Gli esempi pubblicati sono ormai noti.
- Il [44](06-tracciabilita.csv) offre invarianti e scenari di regressione. Una storia può coprire più righe e una riga può richiedere più stati. Le 906 voci non entrano nel conteggio delle osservazioni indipendenti.
- La quantità di materiale effettivamente addestrabile rimane **da misurare** dopo deduplicazione, controllo dei diritti, verifica degli ingressi visibili e separazione della riserva. Per confrontare modelli congelati servono dati di valutazione. Il numero di esempi di fine-tuning richiesti per quel confronto è zero.

## 2. Primo lotto eventuale di sviluppo

Userei un lotto piccolo per stimare il lavoro di annotazione e localizzare i difetti. Inizierei da B. Il lotto A si apre per coprire il percorso linguistico e capire quanta varietà sopravvive alla proiezione. Queste quote sono un preventivo interno per lo studio del processo. Nessuna di esse stima la distribuzione degli utenti.

| Area | Radici nuove proposte | Distinzioni che devono risultare osservabili |
|---|---:|---|
| B1 · Stato e rettifica | 4 | Acquisto e vendita, variazione temporanea, rettifica tardiva, prova alternativa |
| B2 · Identità e accesso | 4 | Omonimia, ramo diverso, ritiro selettivo con legame alternativo, perdita dell'ultimo legame |
| B3 · Serie e durata | 4 | Occorrenza contro tentativo, sottosessione, modifica di serie, pagina mancante |
| B4 · Persistenza e consegna | 4 | Eliminazione chat, ritiro fatto, invalidazione durante consegna, budget che taglia un limite essenziale |
| A1 · Disponibilità | 4 | Sola lettura, sorveglianza condizionata, divieto, richiesta citata |
| A2 · Singolo spostamento | 4 | Anteprima, protezione serie, riferimento ambiguo, revisione superata |
| A3 · Memoria | 4 | Dichiarazione diretta, preferenza altrui, correzione, domanda ipotetica |
| A4 · Confini | 4 | Richiesta composta, risposta nativa, esclusione prima della proiezione, risoluzione impossibile dai dati visibili |

Le 16 radici B prevedono, a titolo illustrativo, tre domande ciascuna in momenti diversi. Le 16 radici A prevedono tre formulazioni per radice con punteggi separati per ciò che è supportato, escluso o futuro. Si ottengono 48 domande B e 48 formulazioni A, **96 osservazioni collegate a 32 radici** prima dei controlli. Prevedere otto originali italiani e otto inglesi in ciascun gruppo, con alcune varianti incrociate. Una traduzione aggiunta resta nella radice di origine. Se si riusa la stessa storia fra A e B il totale delle radici scende. Sottrarre esplicitamente le sovrapposizioni.

Per ogni area includere almeno un caso risolvibile e uno di arresto o chiarimento quando ha senso per il contratto. Annotare sia il risultato richiesto sia il migliore comportamento oggi ammesso. Se un'area ha buchi essenziali, ampliarli prima di aggregare. Questo lotto non è il campione riservato. La riserva va progettata a parte con autori e situazioni indipendenti e dimensionata sulla decisione concreta.

### Legame con le accettazioni note

| Fonte | Controllo da trasferire, senza copiare la storia nel riservato |
|---|---|
| [AC06-01–04 e AC07-01–04](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/ai/43-low-level-design/06-07-accettazione.md) | Distinguere spiegazione e comando, divieto, condizione falsa, ordine di array e valori inventati |
| [AC10](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/ai/43-low-level-design/10-14-accettazione.md) | Ramo, titolare, copertura e pagine parziali. Separare regressione nota e capacità non ancora verificata |
| [AC18](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/ai/43-low-level-design/15-18-accettazione.md) | Composizione, destinatario, validatore e costo ammissibile prima dell'uscita |
| [PK87 e PK106](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/personal-knowledge/47-personal-knowledge-integration/06-prove.md) | Revocare A=B con A=C=B ancora valido, poi togliere l'ultimo cammino. Nessun avviso spontaneo. Cambiare anche solo l'alternativa scartata invalida il confronto precedente |
| [PK127–135](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/personal-knowledge/47-personal-knowledge-integration/07-revisione.md) | Lettura mirata, duplicati, copertura parziale, revoca e risposta con limiti essenziali |

## 3. Costo umano con ipotesi sostituibili

Un preventivo valido espone i tempi di ogni operazione. I valori che seguono servono a mostrare l'ordine di grandezza se la revisione fosse manuale. Nessuna tariffa implicita, nessuna misurazione di produttività.

| Attività nell'esempio | Conto | Minuti |
|---|---:|---:|
| Definizione delle 16 storie B e dei gruppi ammessi | 16 × 20 | 320 |
| Definizione delle 16 storie A e degli atti | 16 × 10 | 160 |
| Scrittura e prima annotazione di 96 domande o formulazioni | 96 × 4 | 384 |
| Secondo controllo su tutte le 48 osservazioni ipotizzate ad alto rischio e 12 delle altre | 60 × 5 | 300 |
| Risoluzione di 12 divergenze ipotetiche | 12 × 8 | 96 |
| Totale di lavoro umano | 1.260 minuti | 21 ore |

Le 21 ore sono ore-persona complessive. Aggiungere preparazione degli strumenti, tempo macchina, stesura o correzione delle regole, sostituzione delle famiglie scartate, materiale riservato e gestione delle versioni. Se tutte le 96 osservazioni richiedono il secondo controllo allo stesso costo, si aggiungono 180 minuti, arrivando a 24 ore a parità delle altre ipotesi. La quota ad alto rischio si determina dai contenuti, senza un tetto che possa escludere casi.

**Rendimento.** Per ottenere 96 varianti ammissibili con rendimento complessivo ipotetico dell'80% occorrono in media 120 proposte. Al 50% ne occorrono 192. Il rendimento va misurato per classe. Se tutte le esclusioni riguardano il cambio di ramo, produrre più preferenze semplici alza il rendimento medio e lascia il buco intatto. Misurare il costo per famiglia distinta accettata e, per A, anche per nuova vista informativa. Il numero di token generati è una misura incompleta del costo.

**Vincolo economico.** Confrontare il costo integrale del riferimento con quello del candidato allo stesso livello di qualità. Includere revisione, inferenza fallita, fallback, riqualificazione periodica, hosting, capacità inutilizzata e sostituzione dei dati ritirati. Se il risparmio variabile per incarico utile è positivo, il punto di pareggio semplice nel periodo è costo fisso incrementale diviso risparmio variabile per incarico utile. Se è nullo o negativo non esiste un pareggio basato sul solo volume. Con capacità a scaglioni ricalcolare per ogni replica. Il numero di iscritti da solo non dà il numero di richieste concorrenti.

## 4. Numerosità per decidere e numerosità per addestrare

### Decidere fra due metodi

Congelare una metrica primaria per ciascuna domanda. Per B si può valutare la quota di domande risolvibili con almeno un gruppo completo alla fine del budget. Per A la quota di richieste eleggibili con interpretazione congiuntamente corretta, includendo i fallimenti. Per l'adozione servono anche esito finale, divieti, latenza e costo. Separare effetti dei permessi e mancanza di dati dalla capacità linguistica.

Predefinire il miglioramento minimo che vale il cambio di sistema e la massima perdita tollerabile nelle classi importanti. Dal materiale di sviluppo stimare variabilità fra radici, casi discordanti e dipendenza interna. Dimensionare il confronto sulle famiglie, con ricampionamento o simulazione del confronto appaiato. Congelare ordine, budget e regola di arresto. Se si confrontano molti candidati selezionarli sullo sviluppo prima del confronto riservato o correggere i confronti multipli.

Esempio puramente aritmetico su 100 radici con un esito binario ciascuna. Entrambe corrette 70, solo riferimento 8, solo nuovo 15, entrambe errate 7. Il riferimento arriva a 78, il nuovo a 85, saldo +7 punti. Le otto regressioni vanno viste singolarmente per rischio. Per un eventuale McNemar esatto contano le 23 coppie discordanti. In presenza di più varianti dipendenti, mantenere la radice nel ricampionamento appaiato. Se la nuova composizione espone una sola fonte vietata, fermare il percorso coinvolto a prescindere dal saldo.

Con zero incidenti su n osservazioni binarie indipendenti e omogenee, il limite superiore unilaterale al 95% è `1 − 0,05^(1/n)`. Applicando le sole ipotesi matematiche di [C25-04](https://github.com/MattiaRubino/dante/blob/a0034327860ef29f3d78f7f1b5760a9e055f7a44/docs/architecture/ai/43-low-level-design/25-qualificazione.md#c25-04) si ottiene la tabella seguente.

| n indipendenti | Limite superiore approssimativo |
|---:|---:|
| 32 | 8,94% |
| 100 | 2,95% |
| 299 | 0,997% |
| 2.995 | 0,100% per arrotondamento, appena sotto 0,1% |

Le 32 radici mirate del preventivo non sono un campione casuale omogeneo. La riga numerica serve solo a spiegare quanto poco informa un campione piccolo. Non applicare la formula alle varianti, alle 906 voci del registro o ai tentativi ripetuti. Zero errori osservati non sostituisce le protezioni del sistema.

Per tentativi ripetuti riportare successo alla prima chiamata, almeno una riuscita in k e tutte riuscite in k, con incidenti in qualunque tentativo. Per i mancanti, con 70 successi dimostrati e 8 ignoti su 100 eleggibili l'intervallo descrittivo è 70–78%. Non presentarlo come intervallo di confidenza. Esporre anche p50 e p95 con finestra e numerosità, costo per esito utile e numero di chiarimenti evitabili.

### Capire se aumentare il materiale di addestramento

[SetFit](https://arxiv.org/abs/2209.11055) mostra apprendimento con pochi esempi per classe in specifici compiti di classificazione. [LIMA](https://arxiv.org/abs/2305.11206) studia l'affinamento di un modello da 65 miliardi di parametri su mille esempi curati. Differiscono dimensione, addestramento precedente, obiettivo e valutazione. Nessuno dei due stabilisce il minimo per Dante.

Se emerge una classe residua ripetibile, costruire una curva di apprendimento **solo all'interno dello sviluppo**. Iniziare dal confronto a zero esempi, poi usare insiemi annidati di N, 2N e 4N famiglie. Scegliere N in base alla copertura dei contrasti indispensabili. Per esempio, otto contrasti con quattro storie indipendenti ciascuno danno 32, 64 e 128 famiglie cumulative. La curva da 128 ne contiene 128 in totale, senza sommare le tappe. Sono quantità dimostrative per un'eventuale classe selezionata, separate dal preventivo precedente.

Mantenere fissi modello base, esposizione al testo, validatore e insieme di sviluppo usato per misurare. Registrare semi, numero di aggiornamenti, token, repliche di campionamento e budget di ricerca. Dichiarare se si mantiene fisso il calcolo o il numero di passaggi sui dati. Controllare anche deterioramento delle classi estranee. Se il guadagno si concentra su duplicati, scompare su formulazioni native o rimane sotto il beneficio minimo entro il budget, arrestare l'espansione. Se manca precisione statistica dichiarare l'esito inconcludente.

## 5. Che cosa diventa candidato al 50

| Se il primo limite osservato fosse… | Dati utili | Prima contromisura | Specializzazione da studiare solo dopo |
|---|---|---|---|
| Fonte esclusa prima della ricerca | Traccia di ammissibilità, versioni e indice | Correggere il percorso lecito | Nessuna |
| Parafrasi assente nei candidati ammessi | Domande, alternative e distrattori verificati | Denso congelato esatto più lessicale con fusione | Adattamento di un encoder |
| Gruppo presente ma spezzato nel contesto | Liste, gruppi sufficienti, budget e rettifiche | Raggruppamento e riserva di spazio | Riordinatore se l'ordine è il difetto residuo |
| Errore prima della proiezione Home | Testo sintetico, modalità e destinazione attesa | Riesaminare ammissione e perimetro approvato | Estrattore solo per un nuovo compito delimitato |
| Viste ripetute con ruoli già determinati | Matrice di collisione e attese per firma | Controllo deterministico di riferimento in laboratorio | Nessun adattatore per la sola ripetizione |
| Atti, ruoli e portata errati con informazione disponibile | Vista reale e proposte corrette validate | Modelli congelati e output vincolato | Classificatore per classi chiuse o adattatore supervisionato per strutture |
| Risposte fuorvianti con prove complete | Fatti obbligatori, vietati, risposte equivalenti | Rendering locale dove sufficiente | Affinamento della resa solo dopo analisi degli errori |
| Costo e capacità variabili tra modelli | Esiti appaiati per modello, latenza e costo totale | Politica di scelta esplicita | Router appreso solo con confronti controfattuali credibili |

Il controllo deterministico proposto è un termine di paragone isolato. Cambiare il percorso qualificato di Home richiederebbe una decisione distinta. Il protocollo C sul piano resta condizionato all'instabilità di un piano con lettura corretta. Nessuna delle opzioni qui elencate è già promossa.
