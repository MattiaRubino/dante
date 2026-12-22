# Dal piano all’esecuzione e al controllo

[F09–F11 e F16](../42-high-level-design/architettura-integrata.md) · [C13](13-piani.md) · [C14](14-contatto.md) · [C15](15-mandati.md) · [C16](16-ripresa.md) · [C17](17-connettori.md)

<a id="piano"></a>

## 1. Contratto del pianificatore

`formulate(goal, method, constraints, evidence, mobility, clock, budget) → Problem | Missing | Unsupported`. `solve(problem, neighborhood, remaining) → CandidateSet | Unknown | Invalid`. `verify(problem, candidate) → Witness | Violation[]`. `prove_necessity(problem, protected_item, witness) → necessary | avoidable | unknown`. `adopt(witness, decision, current_basis, operation)` resta a carico del servizio nativo.

1. Congelare attributi di successo, ordine degli obiettivi, metodi equivalenti, unità, orizzonte completo, fusi di partenza e arrivo, limiti rigidi, divieti e provenienza. Per serie identificare sorgente, coordinata ed eccezione anche se l’istanza entra da fuori finestra. Per sessioni controllare attività padre e stato di registrazione. Un evento civile tutto il giorno segue la regola del proprietario. Un’ambiguità di offset rilevante richiede risoluzione esplicita.
2. Se serve solo una finestra, ordinare e unire le occupazioni complete e sottrarle dall’intervallo richiesto. Per più risorse intersecare le disponibilità compatibili. Esaminare anche margini che oltrepassano il bordo. Intervalli semiaperti, durata e disponibilità in unità esatte. Una finestra lunga esattamente D ammette una partenza. Per capacità maggiori di uno esaminare il carico simultaneo.
3. Per piani vincolati generare intervalli e quantità con il metodo autorizzato. Escludere violazioni prima del punteggio. Ordinare secondo [C12-05](12-criteri.md#c12-05) e [C13-04](13-piani.md#c13-04). Iniziare dalle dipendenze interessate, allargare se necessario entro budget. Le limitazioni temporanee di ricerca non diventano vincoli della persona. E2 interviene solo per una classe equivalente.
4. Verificare fuori dal solver durata attiva e totale, preparazione, pause, recupero, figli, copertura, risorse, vincoli rigidi e tutte le differenze proposte. Per «solo se serve spostare X» fissare X lasciando libere le altre variabili ammesse. Un solo testimone valido a X fermo smentisce il vincolo di necessità. Se manca una dimostrazione completa, comunicare incertezza e inibire lo spostamento condizionato.
5. Presentare differenze con identità delle versioni. Il percorso corrente della [Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/frontend/home/chat.md#L5-L9) conserva numero della proposta, formula richiesta e ramo. Rileggere sotto [guardia](protezione-temporale.md#protocollo). Una modifica fuori fascia può invalidare la necessità. Una modifica non pertinente può essere ignorata solo quando il proprietario ne prova l’indipendenza e il contratto nativo lo permette.

**Caso limite.** Lezione dalle 10 alle 11.10 con preparazione di 10 minuti inclusa. Nuovo inizio 11.30, fine 12.40. Impedimento dalle 11.35 rende invalida la nuova collocazione. Se scompare un altro impegno altrove, la destinazione può restare libera mentre la necessità cambia. L’anteprima resta storia, la conferma richiede una base rivalidata. Uno stato di sessione non modificabile vince sul solver.

<a id="contatto"></a>

## 2. Griglia, risveglio e attenzione

Il primo incarico H05 controlla una condizione campionata. Parametri persistiti `t0` origine della griglia, `p` passo positivo, `D` termine esclusivo, revisione, fuso e occasione. Per scadenze a durata fissa usare istanti, per una futura ricorrenza civile impiegare il servizio temporale. Non sommare 24 ore per costruire un giorno civile.

- Slot dovuti `k ≥ 1` tali che `t0 + k × p < D` e antecedenti alla chiusura dell’obbligo, con le regole di [C23](raccordi.md#misure). Il massimo teorico prima della chiusura è `max(0, ceil((D − t0) / p) − 1)`. Un incarico senza controllo futuro utile non è ammissibile. Scadenza pari a D esclusa. Segnali anticipati hanno identità propria.
- Ogni presa acquisisce revisione, epoca, assegnatario e generazione. Ricalcolare l’ora dopo ogni attesa. Una lettura tardiva può giustificare un’osservazione corrente se ancora utile. Non attribuirla retroattivamente a slot già mancati. Separare puntualità, lettura valida e novità.
- Per una sostituzione di termine conservare ancoraggio, identità dell’occasione e storia di quanto già esigibile. Rivalutare solo scadenze future sotto la nuova revisione. A parità di slot non contare due obblighi a cavallo della transizione. Una modifica non può riattivare un terminale.
- Il segnale di cambio della fonte risveglia lo stesso processo di acquisizione. La tabella dei lavori è la fonte di verità. Una coda bloccata non deve impedire stop e revoca. Incrociare prima dell’inserimento i controlli [T3](05-esecuzione.md#concorrenza). Se il worker è superato scartare il risultato senza consumare un’altra occasione.
- Per una pubblicazione privata H05 impegnare l’unicità nel commit della card. Il termine vincola la decisione logica protetta, valida solo con commit riuscito. Non promettere visibilità o lettura entro D. La card descrive il controllo effettuato e non garantisce che l’intervallo resti libero.

**Arbitraggio fra iniziative.** I controlli dell’utente hanno priorità. Valutare poi obblighi espliciti ancora utili, quindi iniziative facoltative. Fra obblighi comparabili prevale la prima scadenza utile compatibile con le quote per titolare. Per una scoperta calcolare identità della causa, ultima revisione materiale, destinatario, canale e finestra utile. In assenza di novità aggiornare solo la voce esistente se autorizzato. Senza budget qualificato di interruzione, nessuna interruzione. Usare [DROP, RECHECK, DEFER, PANEL, DIGEST e INTERRUPT](14-contatto.md#c14-05) soltanto sulle superfici ammesse. Un avviso richiesto non viene declassato a suggerimento per esaurimento del budget facoltativo.

<a id="strumenti"></a>

## 3. Registro delle operazioni

Ogni operazione che può produrre lavoro distingue i suoi passi contrattuali da eventuali nuove iniziative. Registrare la [causa canonica](cicli-automazioni.md#dati) e applicare il [controllo di ammissione](cicli-automazioni.md#ammissione) prima di accodare un altro automatismo, inclusi i rientri differiti.

Ogni ingresso del registro di capacità associa versione, proprietario, tipo di comando, schema di argomenti e risultato, letture necessarie, effetti indiretti, facoltà, prova di attualità, confine atomico, identità di ripetizione, reversibilità, scadenza e stato in caso di esito incerto. Un profilo sconosciuto è indisponibile. Il modello non sceglie credenziali, metodo HTTP, URL arbitrari o funzioni interne.

| Capacità logica | Proprietario e prova | Scrittura e condizione di arresto |
|---|---|---|
| availability.read | Temporal, calendario completo e revisione del perimetro | Nessuna scrittura di agenda. UNKNOWN se copertura insufficiente. |
| watch.admit / replace / stop | Servizio incarichi, [ricevuta autonoma](incarichi-ricevute.md#comandi) | Comando distinto dalla consultazione. Nessuna seconda occasione su sostituzione. |
| timeline.preview | Proprietario Temporal, differenze e stato materiale | La simulazione non produce conferma riutilizzabile. |
| timeline.request / accept | Servizio nativo, chiave e fase distinte, stato risultante verificato | Fermarsi su ramo non attivo, versione, ora, policy o mandato superati. Non pubblicare successo su proposta pendente. |
| memory.inspect / correct / restrict | Proprietario memoria, dimensioni e scopo | Controllo dell’utente indipendente dal modello. Invalidare riuso e derivati nel perimetro richiesto. |
| panel.publish | Pannello, unicità di occasione, diritto al contenuto e istante | Commit condiviso per H05. Se la card non può essere inserita non dichiarare PUBLISHED. |
| connector.observe / reconcile | Collegamento attivo e operazione remota ammessa | Sola lettura limitata. Una credenziale valida non concede automaticamente una modifica. |
| connector.write | Profilo separato per singola API, operazione, destinatario, stato e deduplica | Disattivato finché manca prova del contratto. Nessun fallback automatico da un canale all’altro. |

**Confini fra conferme.** Il profilo A–D consente un’azione quando il potere e il servizio sono sufficienti. Sul candidato una proposta chat collega persona, account, sessione, ramo, revisione e fuso. Conservare il [controllo del candidato](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md#L335-L347). Una generica risposta affermativa, una citazione o una ripresa su altro ramo non riattiva la proposta. Per una decisione ad alto impatto non rappresentabile rimandare alla superficie nativa se disponibile. Una sostituzione della logica di conferma deve esplicitare la stessa prova o una nuova regola approvata.

**Connettori.** Salvare cursori solo dopo tutte le pagine e la validazione della generazione. Un segnale di cambio non contiene necessariamente il nuovo stato. Numerazione crescente non implica contiguità del provider. Non confonderla con la sequenza interna del registro. Con errore di un singolo calendario rendere incompleta la conclusione interessata. Un POST forse partito con esito non provato passa al riconciliatore. Un client con permesso revocato non recupera il potere grazie alla validità della chiave di ripetizione.

<a id="esercizio"></a>

## 4. Esercizio, anomalie e ritorno controllato

| Segnale e denominatore | Decisione meccanica | Prima prova da consultare |
|---|---|---|
| Una conseguenza incompatibile con il mandato o un destinatario errato | Sospendere la capacità corrispondente e preservare controllo/ritiro. Allargare se l’ambito del difetto è sconosciuto. | Decisione, versione, destinazione effettiva e ricevuta minimizzata. |
| Mancanza o duplicazione di un effetto già attestato | Inibire nuovi tentativi incompatibili, isolare e riconciliare. | Identità di comando, collegamento nativo, transazione e stato della consegna. |
| Crescita delle scadenze mancate fra le esigibili | Ridurre il lavoro facoltativo e verificare la capacità residua. Non nascondere le scadenze già perse. | Epoca, generazioni, attese, coda e riserva di connessioni per i figli. |
| Ritardo fra ritiro e ultimo consumer allineato | Bloccare le letture della generazione interessata fino a prova. | Barriera sincrona, elenco consumer e relative revisioni. |
| Prenotazione superata o saldo non ricomponibile | Sospendere la nuova spesa sul perimetro. | [Registro C22](incarichi-ricevute.md#passaggio), tariffa e prova del fornitore. |
| Nuova versione non legge un riferimento precedente | Fermare le sole capacità incompatibili, conservare il lettore storico o correggere in avanti. | Manifesto H26, prima scrittura incompatibile e [ripristino](riapertura.md#riconciliazione). |

Distinguere tempo di accettazione, prima informazione utile verificata, fine del turno e prova della conseguenza. Per una misura di qualità registrare popolazione ammessa, esclusioni, revisione, campione, costo complessivo e danni. Per una capacità che deve riuscire con continuità misurare anche quanti casi superano tutte le ripetizioni, separatamente dai casi risolti almeno una volta. Comandi nativi e permessi hanno invarianti obbligatori indipendenti dalla media.

**Sostituzione progressiva.** Confrontare in sola lettura proiezioni e decisioni. Per attività onerose o dati personali l’affiancamento richiede il medesimo perimetro ammesso e un budget proprio. Nel passaggio di proprietà drenare le vecchie partenze, verificare gli obblighi in corso, cambiare epoca e abilitare un solo esecutore. Arrestare in caso di regressione materiale. Un ritorno di versione dopo dati incompatibili richiede un interprete idoneo. Una seconda esecuzione non serve come metodo di confronto.
