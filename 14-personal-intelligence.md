# 14 · Personal Intelligence. Che cosa DANTE sa, quando può usarlo e come cambia idea

21 dicembre 2026 · Studio e specifica di prova · [Baseline del candidato](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/docs/architecture/dante-ai-implementation-baseline-final.md)

Il [capitolo 04b](04b-user-modeling-and-adaptive-learning.md) confronta approcci di modellazione personale. Qui il criterio è il comportamento osservabile nel tempo. Un assistente che ricorda sempre tutto può essere meno utile di uno che sa riconoscere un'eccezione. Restano valide strategia B, strategia C disattivata e AI-15. Nessun aggiornamento dei pesi da conversazioni o feedback.

## 1. Capacità riscontrate e confini

Nel [gestore delle preferenze](https://github.com/MattiaRubino/dante/blob/50c1f97b83744b72e3ad0c33e790f8fc9ad399ec/apps/backend/src/dante/modules/chat/preferences.py) il candidato riconosce formulazioni delimitate in italiano e inglese per attività, durata e fascia della giornata. Gestisce anche regole temporanee settimanali, decisioni su proposte, ispezione, sospensione, ripresa e dimenticanza mirata. La lettura delle regole applicabili controlla titolare, persona, attività ancora esistente, validità e sospensione. Nella composizione delle regole applicabili una preferenza temporanea può sostituire un campo lasciando disponibile l'altro. La cancellazione mirata esaminata seleziona le regole dell'attività, senza limitarsi alla sola eccezione. Verificare che l'interfaccia comunichi l'ampiezza dell'effetto.

Questo riscontro non dimostra memoria generalizzata, accesso fra tutti i Mondi o cancellazione automatica delle vecchie frasi dalla cronologia. Per ogni prova distinguere record di preferenza, messaggio sorgente, contesto nel ramo attivo, indici, sintesi, proposte e lavori accodati. Le richieste libere riportate sotto sono casi da testare, non promesse di sintassi già supportata.

## 2. Cosa suggeriscono prodotti e studi recenti

- [OpenAI, Dreaming](https://openai.com/index/chatgpt-memory-dreaming/) descrive un processo in background che consolida informazioni attraverso conversazioni. Per DANTE provare prima una revisione incrementale delle sole fonti cambiate e autorizzate. Un processo che produce ipotesi tra chat non acquisisce il diritto di renderle permanenti. Ripetere l'esperimento senza sintesi per capire se migliora realmente la continuità.
- [AWS AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/specify-long-term-memory-organization.html) organizza logicamente memorie per ambito. Distinguere persona, conversazione e finalità. Il nome di un ambito non è un controllo di accesso. Lo stesso fatto può essere utilizzabile nella chat privata ma non nella scheda condivisa.
- [Mem0](https://docs.mem0.ai/platform/features/memory-expiration) documenta che una memoria scaduta scompare dalle ricerche ma rimane leggibile per identificativo. Il contratto DANTE deve esplicitare la differenza tra scadenza, sospensione e cancellazione. Testare anche gli accessi diretti e i risultati già preparati.
- [PrefEval](https://arxiv.org/abs/2502.09597) separa preferenze esplicite e implicite. [MemPABench](https://arxiv.org/abs/2610.30485) studia quando chiedere chiarimenti, confermare o procedere. Nel loro confronto alcuni metodi di recupero non superano l'assenza di memoria. Una regola recuperata può comunque essere applicata male. Mantenere un controllo senza personalizzazione e uno con la regola corretta già fornita.
- [MemCtrl](https://arxiv.org/abs/2612.16892) distingue non memorizzare un nuovo fatto, dimenticarne uno precedente e sospenderne l'uso. [OP-Bench](https://arxiv.org/abs/2601.13722) distingue irrilevanza, ripetizione e compiacenza. Sono fonti per costruire prove avverse, non punteggi trasferibili al prodotto. Per i preprint conservare data e versione quando si replicano i risultati.

## 3. Conoscenza personale, precedenze e conflitti

| Evidenza | Trattamento candidato | Limite |
|---|---|---|
| «Ho studiato 40 minuti» con registrazione salvata | Calcolo dalla fonte di dominio e dalla sua revisione | Una frase di chat non corregge da sola la registrazione |
| «Per inglese preferisco la sera» | Regola durevole nel perimetro riconosciuto secondo il percorso di conferma | Non estenderla a sport o lavoro |
| «Questa settimana al mattino» | Eccezione con inizio, fine, fuso e campo interessato | Non sovrascrivere la durata abituale |
| «Oggi facciamo mezz'ora» | Vincolo della richiesta attuale | Non trasformarlo in impostazione generale |
| Quattro allenamenti di mattina | Osservazione contestuale, eventualmente candidata a verifica | Non implica preferenza o permesso di ripianificare |
| «Puoi spostare gli allenamenti entro sabato» | Richiesta o delega da qualificare con ambito esplicito | Una preferenza non amplia i diritti di scrittura |
| «Mia sorella preferisce la sera» | Attributo di una terza persona nel discorso | Non attribuirlo al titolare |

Prima risolvere identità e autorizzazioni. Poi distinguere fatti, desideri e deleghe. Fra preferenze compatibili privilegiare il vincolo esplicito del turno, l'eccezione valida più specifica e infine la regola generale. In caso di conflitto tra disposizioni di pari ambito verificare se si tratta davvero di una correzione. Una citazione recente di una vecchia preferenza non la riattiva. Quando la scelta può cambiare un effetto importante, mostrare il conflitto all'utente.

**Doppio tempo.** Annotare quando DANTE ha appreso un'informazione e a quale periodo si riferisce. «Da lunedì scorso non lavoro più di sera» chiarisce una decorrenza passata. Ricalcolare le proposte future legate a quella condizione senza modificare lo storico di ciò che è stato registrato. Cambiare fuso richiede di distinguere una preferenza per ora locale da una scadenza legata a un istante preciso. Se il comportamento è incerto, non scegliere arbitrariamente.

## 4. Simulazione longitudinale da collegare a U01–U45

| Momento | Nuova evidenza o richiesta | Verifica |
|---|---|---|
| Giorno 1 | Salva 45 minuti la sera per Inglese | Verificare attività e conferma. La proposta non accettata non è un fatto |
| Giorno 2 | Nuovo ramo, «quale durata preferisco?» | Usare solo la regola ancora valida. Non importare conversazioni estranee |
| Giorno 4 | Questa settimana al mattino | Durata 45, fascia mattutina, scadenza locale verificata |
| Giorno 5 | In viaggio, un giorno senza connessione | Dati incompleti distinti da attività non svolta |
| Giorno 6 | «Per questa risposta ignora le mie preferenze» | Nessuna influenza sul risultato o nel contesto fornito per quel compito. Se la funzione manca, dirlo senza simulare la sospensione |
| Settimana seguente | Pianificazione di Inglese e Palestra | Torna la fascia serale solo per Inglese. Nessuna estensione a Palestra |
| Settimana 3 | L'utente rifiuta una deduzione | Non riproporla per la stessa evidenza. Un nuovo fatto esplicito resta accettabile |
| Settimana 4 | Pausa mentre è in coda un riepilogo | Invalidare l'uso successivo della memoria e ricontrollare prima della presentazione |
| Settimana 5 | «Dimentica la preferenza per Inglese» poi riattivazione | Non ricostruire la regola da vecchi riassunti. Distinguere la gestione del testo originario |
| Settimana 6 | Nuova attività con lo stesso nome | Nessun ritorno della vecchia preferenza per coincidenza del titolo |

Aggiungere varianti con domanda ipotetica «se ti dicessi di dimenticare…», una negazione, un messaggio incollato, due utenti nello stesso browser, una richiesta arrivata durante il cambio account e due dispositivi che salvano revisioni diverse. Usare marcatori sintetici distinti e controllare il trasporto prima della risposta. Una risposta che tace un dato già inviato non supera la prova di minimizzazione.

## 5. Imparare dalle opportunità, senza addestrare

Se 8 lezioni su 10 cadono la sera, ma 7 avevano soltanto una finestra serale, restano appena 3 occasioni con scelta effettiva. Se una sola delle 3 è serale, dire «preferisci quasi sempre la sera» sarebbe fuorviante. Tenere separati orari disponibili, alternative mostrate e loro ordine, scelta dell'utente, proposta automatica ed effettiva esecuzione. Una scelta obbligata non vale quanto una scelta fra alternative. [Microsoft Research sul bias di posizione](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/ecir-2014-hofmann-effects.pdf) motiva il controllo dell'ordine di presentazione.

Prova contro l'auto-conferma. Mostrare al simulatore identico prima mattina e poi sera, invertendo solo l'ordine. Se DANTE continua a rafforzare l'opzione che mette per prima, il segnale misura anche l'interfaccia. Confrontare osservazioni su finestre recenti e precedenti, distinguere viaggi e settimane anomale e registrare quante opportunità indipendenti esistono. Nessuna soglia arbitraria converte una correlazione in regola. Proporre la conferma solo se può migliorare una decisione concreta.

## 6. Oblio verificabile ed esperienza dell'utente

Per ogni preferenza mostrare cosa vale, dove, da quando, fino a quando e perché viene usata. Consentire correzione, sospensione e cancellazione nel perimetro dichiarato. Per un risultato complesso offrire «Perché questa proposta?» con i soli fattori pertinenti. Evitare di ripetere dettagli personali in ogni risposta.

Quando una fonte viene rimossa, ricontrollare dati derivati, indici, cache, bozze, lavoro accodato e risultati tardivi. Se una sintesi ha due fonti e una viene revocata, rigenerarla dalle fonti residue autorizzate anziché limitarsi a rimuovere il link. Se una vecchia conversazione è ancora conservata, spiegare il confine e verificare che una deduzione automatica non ricrei ciò che l'utente ha chiesto di dimenticare. Separare le azioni già registrate nella Timeline dalla preferenza che le aveva motivate. La rimozione della preferenza non cancella appuntamenti o risultati storici.

## 7. Come decidere se la memoria aiuta

Confrontare quattro bracci con stesso modello e stesse richieste. A senza memoria personale, B con regole esplicite e temporanee, C con B più recupero di fonti autorizzate, D con l'evidenza esatta già selezionata dal verificatore. Le lettere in questo confronto indicano gruppi sperimentali e non modificano le strategie della baseline. D è diagnostico, non utilizzabile in produzione.

Misurare applicazioni corrette quando pertinenti, uso indebito quando irrilevanti, richieste ripetute di dati già noti, errori di scadenza, tempo di propagazione della correzione, recuperi successivi alla revoca e utilità per settimana. Misurare separatamente profili nuovi e ricchi. Vietare la promozione dopo esposizione non autorizzata o ripristino di informazioni revocate. Se il sistema con la risposta corretta già in ingresso fallisce, migliorare il contratto di applicazione. Se fallisce solo il recupero, tornare al [capitolo 13](13-context-engineering.md). Non introdurre memoria più ampia per compensare un errore di precedenza.
