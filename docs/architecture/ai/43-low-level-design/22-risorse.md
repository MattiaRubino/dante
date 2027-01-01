# C22 · Costi, quote e profili di servizio · Specifiche

[Indice 42](../42-high-level-design/README.md#indice) · [Studio 41](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#b13c) · [Disegno](../42-high-level-design/22-economia.md) · [Fonti](../42-high-level-design/19-22-evidenze.md#h22) · [Scenari](19-22-accettazione.md#ac22) · [Revisione](19-22-revisione.md#insieme)

**22 dicembre 2026 · Specifica.** Obiettivo di C22 è dare ad ogni operazione un limite verificabile prima della spesa, una misura dopo l’uso e un esito controllabile anche in caso di interruzione. I simboli per i movimenti durevoli sono proposti. La terminologia di [Resource](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/contracts/resource.py#L11-L31) resta invariata.

<a id="c22-01"></a>

## C22-01 · Profilo e versione della politica

Definire un profilo interno per attività con revisione immutabile, periodo di efficacia, capacità ammissibili, precedenze H21, massimi per lavoro e per passo, limiti di invocazioni e tentativi, classi di costo, deadline, classi di dati ammesse da H20 come limite superiore e decisione in caso di esaurimento. I piani commerciali, se introdotti, riferiscono combinazioni di profili. Evitare rami di codice sul nome dell’abbonamento.

Ordine di ammissione per ogni nuovo passo.

1. Caricare il lavoro corrente e deduplicare il comando. Un esito storico consultabile non avvia una seconda inferenza per essere mostrato.
2. Verificare autorità, perimetro dei dati, prove richieste e scadenza. Rimuovere i percorsi che non possono conservare le garanzie.
3. Identificare i percorsi qualificati per il compito e il carico. Applicare i limiti più restrittivi fra profilo del mandato e regole attuali. Un diritto commerciale non espande il mandato.
4. Stimare consumo nominale e massimo impegnabile per ogni via. Includere il seguito necessario. Separare le revisioni opzionali, che possono essere rifiutate.
5. Selezionare una via sostenibile. Se è più limitata comunicarne l'effetto sul risultato. Una prova meno forte non può essere presentata come equivalente.
6. Prenotare le dimensioni necessarie e, prima dell’uscita, verificare di nuovo autorità, termine e disponibilità. Un rifiuto preliminare privo di invio non genera consumo esterno artificiale.

<a id="c22-02"></a>

## C22-02 · Dimensioni, granularità e finestre

| Dimensione | Unità e ambito | Quando consumare o liberare |
|---|---|---|
| Costo previsto del provider | Importo esatto per valuta, progetto, tariffa e richiesta | Riservare il massimo ammissibile prima dell'uscita. Regolare sulla prova valida, trattenere l’incertezza. |
| Richieste e token del servizio | Richieste, token o altra unità entro il limite pubblicato per endpoint, organizzazione, progetto o gruppo modelli | Applicare la convenzione del servizio. Una richiesta respinta può avere inciso sul limite tecnico. Il costo monetario segue un’altra prova. |
| Calcolo controllato da Dante | Slot, tempo CPU, GPU, memoria residente, letture e tempo solver | Riservare il picco pertinente, misurare uso e liberazione effettiva. Conteggiare l’uso anche se l’output non viene pubblicato. |
| Qualità facoltativa | Confronti, passi, invocazioni o volume per tipo di lavoro | Fermare ulteriori approfondimenti al limite. Salvaguardare la verifica finale obbligatoria. |
| Contatto | Occasione e ambito di attenzione H14 | La riconsegna della stessa card non è una nuova occasione. Una seconda notifica è un’altra decisione. |
| Eventuale credito commerciale | Unità definita dal prodotto e versione della regola | Applicare solo dopo definizione del contratto commerciale. Una chiamata al provider non coincide necessariamente con un consumo dell’utente. |

Per ogni limite dichiarare proprietà, unità, soggetto di consumo, periodo, capacità iniziale, eventuale ripristino graduale, arretrato ammesso e criterio di imputazione. Distinguere intervallo fisso UTC, periodo civile con zona e regola DST, finestra mobile e frequenza sostenuta con picchi limitati. Un giorno civile non dura necessariamente 24 ore. Per una finestra mobile rigida verificare le singole scadenze o usare un’approssimazione conservativa che non conceda credito prima del dovuto. Un token bucket consente picchi e non è equivalente a ogni finestra mobile rigida.

Associare una nuova prenotazione alla versione e finestra applicabili. Per addebiti secondo il momento di invio ricontrollare la finestra se il lavoro ha aspettato. Spostare o aggiornare la riserva atomicamente senza lasciarla libera fra due periodi. Una ricevuta tardiva rettifica la prenotazione originaria. Se il provider attribuisce il costo a un periodo diverso, riconciliare i due riferimenti, senza secondo consumo economico.

**Applicazione G15.** Nel [confronto interno](../../../../apps/backend/src/dante/modules/intelligence/application/exposure.py) il titolare associa a ogni via e tariffa una politica datata con le dimensioni obbligatorie. In presenza di un catalogo sono esclusi buchi, sovrapposizioni e regressioni di versione. Il passaggio alla nuova politica conserva anche le dimensioni di quella iniziale. I contatori di servizio sono condivisi per identità di ambito, anche fra vie diverse.

Per richieste fisiche e token allocati il titolare può indicare picco, capacità iniziale, quantità di ricarica e intervallo. Il debito è intero in unità per microsecondi di intervallo. Il tempo riduce il debito fino a zero. La prenotazione occupa spazio ma non anticipa la ricarica. Il passaggio al tentativo consuma il massimo una volta. Se l'invio è escluso, ricalcolare dall'origine del periodo di consumo ancora aperto. Una rettifica monetaria non altera la frequenza. Nessuna scansione dello storico per concedere il tentativo. Il confronto non autorizza un trasporto e non presume le soglie del servizio remoto. La finestra mobile effettiva di Home resta in [PostgreSQL](../../../../apps/backend/src/dante/modules/chat/quota.py). [Prove congiunte](../../../workstreams/44-implementation-plan/registro.md#picchi-rettifiche).

<a id="c22-03"></a>

## C22-03 · Contratto tariffario e normalizzazione

Ogni tariffa ha identificativo, fonte datata, intervallo di validità, provider, prodotto, modello e versione risolta, regione e modalità applicabili, valuta, unità di listino, fasce, arrotondamento, regole sull’ingresso, generazione, ragionamento, cache, strumenti, storage e costi fissi. Includere modalità differita e priorità se cambiano tariffa. Se è possibile attraversare una fascia, valutare il massimo sull’intero intervallo ammesso secondo le regole del listino. Non assumere che la fascia superiore si applichi solo all’eccedenza.

Normalizzare al confine del singolo adattatore. Esempio di convenzione con ingresso totale inclusivo e porzioni disgiunte. L’uscita totale nell’esempio include il ragionamento. I campi di dettaglio non si aggiungono al totale due volte.

```text
ordinary = input_total - cache_read - sum(cache_write_by_class)
require ordinary >= 0
require 0 <= reasoning_in_output <= output_total
model_cost = (ordinary × price_in
              + cache_read × price_read
              + sum(cache_write_class × price_write_class)
              + output_total × price_out) / price_unit
gross_cost = model_cost + separately_metered_tools + other_billable_items
```

Per un provider con campi disgiunti costruire prima il totale corretto. Per uso di strumenti incluso o fatturato a parte seguire il contratto della funzione concreta. Se un campo opzionale è assente, interpretarlo come zero solo se il protocollo qualificato attribuisce quel significato all’assenza. Rifiutare numeri negativi, incongruenze, unità inattese e modello diverso da quello ammesso. Un risultato semanticamente sbagliato può avere una ricevuta di consumo valida.

**Punto di innesto.** [Tariff.cost](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/attempts.py#L35-L64) calcola il profilo ristretto del candidato e considera non risolvibili alcuni consumi, incluso `tool_use_tokens` positivo. [Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py#L138-L159) controlla configurazione ed estrae le misure di quel percorso. Per strumenti, formati o periodi cache diversi serve un adattatore qualificato, senza estendere automaticamente quella formula.

**Home.** Confrontare versione e valori della tariffa, costi di cache e limiti di ingresso e uscita con il profilo qualificato anche per gli interpreti. Se durata della cache, strumenti o configurazione non corrispondono, escludere la via prima della rete. Il profilo storico resta leggibile per la regolazione di un tentativo già avvenuto.

**Perimetro verificato della Home.** Alla rilettura del 1 gennaio 2027, il [listino Standard Short](https://developers.openai.com/api/docs/pricing) concorda con [le tariffe congelate](../../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py) per Luna, Terra e Sol. La composizione Home è limitata a risposte sincrone brevi senza strumenti. Il [lettore](../../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py) accetta il profilo implicito di scrittura a 30 minuti. Se la risposta dichiara opzioni differenti o incomplete non qualificare il costo. La durata minima tariffaria e l'eventuale durata massima di conservazione sono distinte.

Per questi modelli il [prefisso visibile minimo](https://developers.openai.com/api/docs/guides/prompt-caching) è di 1.024 token. Un ingresso totale più corto esclude la scrittura anche senza contatore. Dalla soglia inclusa il contatore di scrittura mancante lascia il costo ignoto. Con contatori completi sottrarre letture e scritture prima di applicare il prezzo ordinario al resto. Un rifiuto esplicito può ancora attestare l'esposizione. La verifica del listino pubblico è circoscritta alla data osservata. Non certifica trattamenti, prezzi negoziati o futura durata commerciale.

**Listino storico.** Per regolare i tentativi ritirati ricostruire ruolo, tariffa e massimo dal [listino datato](../../../../apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py) anche se il modello esce dal catalogo attivo. Un contatore `tool_use_tokens` presente nel profilo senza strumenti richiede lo zero intero. Bloccare la qualificazione del contenuto se il consumo non è interpretabile. Un rifiuto esplicito può ancora attestare l'esposizione con consumo ignoto. L'alias di sviluppo non prova la versione effettivamente servita in produzione.

<a id="unita-home"></a>

### Unità monetaria della Home privata

**Decisione per [C19-01](19-persistenza.md#c19-01).** Il [dominio](../../../domain/concepts/monetary-amount.md) richiede una valuta inequivocabile. Per i soli costi AI della Home privata fissare USD e scala 9 per turno, tentativo, massimale, quota, prova e rettifica. Un dollaro equivale a 1 000 000 000 unità. Ogni campo monetario accetta da 0 a 9 223 372 036 854 775 807 unità incluse. Il massimo fisico non concede budget.

1. Calcolare con prezzi decimali esatti e contatori interi. [Convertire](../../../../apps/backend/src/dante/modules/intelligence/application/attempts.py) solo al confine del registro. Rifiutare importi negativi, non finiti o fuori scala. Un residuo positivo inferiore all’unità alza la riserva all’intero successivo. Un dato confermato con frazioni di unità non è rappresentabile. Conservare l’esposizione, senza troncare o inventare un saldo.
2. Verificare anche la somma del turno dopo un incremento, prima di scrivere. Una sostituzione a zero è esplicita. Il massimo di un campo non limita il calcolo aggregato su più righe. Confrontare le somme con le quote correnti senza conversioni in virgola mobile.
3. Per una valuta o scala diversa introdurre un formato distinto, qualificare listino e lettore storico e riconciliare le posizioni prima della commutazione. Una vecchia ricevuta conserva per sempre l’unità originale.

**Motivazione.** La scala fissa copre il listino qualificato e conserva la continuità con lo storico. Il tipo [Money di Google Cloud](https://docs.cloud.google.com/billing/docs/reference/rest/Shared.Types/Money) distingue valuta, unità e frazione al miliardesimo. [Stripe](https://docs.stripe.com/currencies) specifica l’unità degli importi nelle API. Sono precedenti per la rappresentazione esplicita delle unità. Per Dante la scelta di un unico intero sfrutta la scala costante e il costo inferiore dell’aritmetica intera documentato da [PostgreSQL](https://www.postgresql.org/docs/18/datatype-numeric.html). [Prove del candidato](../../../workstreams/44-implementation-plan/registro.md#unita-home).

<a id="c22-04"></a>

## C22-04 · Riscontro quantitativo sul candidato

Negli [adattatori Home](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/home.py#L27-L45), INPUT vale 18.432 e OUTPUT 1.536. Il [planner](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/planner.py#L55-L66) usa la loro somma come `context_tokens`. Sia il [calcolo iniziale](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/planner.py#L258-L276) sia la [presa del tentativo](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/ledger.py#L139-L173) usano il limite di contesto come limite prudenziale di ingresso e il massimo di uscita separato. La [regia](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/dialogue.py#L588-L596) ne spiega il motivo per i percorsi live considerati. La dimensione in byte della proiezione non misura i token fatturati.

Con `context_tokens = 19.968`, uscita 1.536, [prezzi congelati](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/adapters/outbound/model/pricing.py#L7-L25) e `ceiling = massimo_ingresso × max(prezzo_in, lettura, scrittura) + massimo_uscita × prezzo_out`, si ottengono i valori sotto per una chiamata al massimo configurato. Prezzi in USD per milione, importi in USD. Ricostruzione statica, senza invocazioni.

| Profilo Home | Ingresso prudenziale | Uscita | Riserva teorica | Unità tecniche da 10⁻⁹ USD |
|---|---:|---:|---:|---:|
| Luna | 19.968 × 0,125 | 1.536 × 0,5 | 0,003264 | 3.264.000 |
| Terra | 19.968 × 1,25 | 1.536 × 5 | 0,032640 | 32.640.000 |
| Sol | 19.968 × 2,5 | 1.536 × 10 | 0,065280 | 65.280.000 |

**Conseguenza pratica.** A parità di quei massimi, per ammettere una successiva invocazione Sol sotto il tetto di 0,10 USD occorre che il costo già impegnato nel turno sia al massimo 0,034720 USD. Con 0,035000 USD la sola somma arriverebbe a 0,100280. Anche sotto soglia restano tutte le altre condizioni, compresi esito precedente, limite globale, disponibilità della rotta e ammissibilità della revisione. Il calcolo non implica che la strategia selezioni proprio quella coppia.

Le tariffe sono una fotografia del candidato. Nei profili futuri non affidarsi al troncamento per convertire frazioni non rappresentabili. Riservare arrotondando prudentemente verso l’alto alla precisione del registro, conservare l’importo esatto e distinguere il conguaglio di fatturazione. Una configurazione trovata nel dizionario prezzi ma assente dalle rotte ammesse non diventa selezionabile.

**Verifica riproducibile.** Confrontare i massimi degli interpreti e del dialogo in entrambe le lingue con i rispettivi lettori storici. Ripetere sul residuo esatto e con una unità in meno anche a precisione decimale ridotta. Al riavvio distinguere il massimo originario conservato per controllo, la somma delle riserve dei tentativi effettivi e l'importo ancora impegnato. In assenza provata di invio il primo può essere positivo anche quando l'ultimo è zero. [Riscontro sul candidato](../../../workstreams/44-implementation-plan/registro.md#conti-profili).

<a id="c22-05"></a>

## C22-05 · Riserva atomica su più limiti

Per un’automazione includere il [limite condiviso della causa](cicli-automazioni.md#limiti) tra le dimensioni pertinenti della stessa riserva. Non duplicare il costo sul padre. Conservare il collegamento al tentativo anche in caso di incertezza o cambio di finestra.

Relazioni proposte per il requisito durevole. Definizione del limite e finestra, importo disponibile ricostruibile, prenotazione del lavoro, allocazioni figlie per tentativo, movimenti di regolazione e prove con identità propria. L’identità del movimento comprende sorgente, ambito e identificativo del fatto o rettifica. Il record di ammissione conserva la versione della tariffa e i limiti effettivi. Una sola autorità scrive ciascun saldo.

Per una dimensione additiva e una finestra il margine è `limite_effettivo − consumato_confermato − esposizione_aperta − riserva_libera_di_lavori_ammessi`. Le voci devono essere disgiunte. Una prenotazione trasferita da un lavoro a un tentativo non si somma alla prenotazione del genitore. Per dimensioni simultanee come VRAM usare invece il vincolo di capacità di C21.

1. Normalizzare chiave, perimetro, versione, dimensioni e quantità. Richiamare la prenotazione già esistente a parità d’intento. Rifiutare il riuso incompatibile.
2. Nella stessa transazione identificare tutte le righe interessate, comprese account, progetto provider e limite globale ove necessari. Inizializzare assenze soltanto con configurazioni valide e chiavi uniche. Acquisire in ordine canonico comune a tutti i chiamanti e compatibile con C19. Nessuna riserva parziale se un limite manca.
3. Confrontare domanda incrementale e residuo per ogni dimensione. Se una fallisce, annullare l’insieme e riferire il motivo compatibile con la visibilità dell’utente. Per una capacità esterna non controllata localmente il margine interno non equivale a una prenotazione presso quel servizio.
4. Vincolare le quantità al lavoro e alla scadenza. Al dispatch trasferire la parte necessaria al tentativo esclusivo in C16. Se la nuova via richiede più margine, ottenere prima la differenza su tutti i limiti. Nessuna rete durante la transazione.
5. Se cade la condizione prima di qualunque invio dimostrabile, restituire la parte non necessaria al genitore attivo oppure alla disponibilità. Se l’invio è possibile mantenere l'esposizione. La scadenza della presa non libera da sola un costo sconosciuto.

**Contesa.** Due account hanno individualmente margine per 0,065280 ma il progetto condiviso ha 0,090000. La prima ammissione lascia 0,024720. La seconda fallisce su quel tetto e non deve consumare il budget del secondo account. Se il servizio viene saturato dal lock globale, valutare porzioni di capacità preassegnate e riconciliabili. Mai concedere a ogni replica l’intero residuo.

**Confronto locale.** Il [registro di previsione](../../../../apps/backend/src/dante/modules/intelligence/application/exposure.py) indicizza finestre per ambito e unità, tentativi e saldi. Sotto lo stesso lock ricontrolla il predecessore anche al trasferimento. Un superamento tardivo in denaro o token impedisce la spesa dipendente anche su una via diversa. Confrontare le scadenze come istanti UTC. Il registro locale non concede facoltà di invio e non sostituisce il proprietario PostgreSQL.

**Applicazione a Home privata.** La [politica di progetto](../../../database/README.md#shared-home-quotas) fissa massimi cumulativi in nanodollari e limiti mobili interni su chiamate e token, per progetto e singolo account. Nell'unico progetto il tetto di processo rimane un limite ulteriore. Nessun credito commerciale implicito. L'assenza del controllo o della politica impedisce la spesa. Per ogni [decisione](../../../../apps/backend/src/dante/modules/chat/quota.py) leggere sotto il lock comune in `READ COMMITTED` l'ultima versione impegnata e quella di ammissione. Applicare entrambe anche quando prevedono finestre di durate diverse. Escludere trasferimenti con tempo anteriore alla presa. Il primo invio richiede stessa tariffa e stessi massimi, mentre la revisione richiede un nuovo margine completo.

Contare i costi sul turno una sola volta. Per il limite tecnico, contare la presa ancora esposta senza tentativi oppure le singole allocazioni fisiche. Al trasferimento omettere la presa sostituita e verificare la nuova allocazione nello stesso blocco. Includere solo istanti strettamente successivi all'inizio della finestra mobile in UTC, conservando prudenzialmente anche quelli diventati futuri. Se mancano misure certe usare il massimo impegnato. Per lo storico privo anche del massimo, negare la spesa soggetta al relativo limite di token finché il dato rientra nella finestra. Una rettifica monetaria non riscrive l'istante o la misura tecnica. La cancellazione del testo non restituisce credito.

La presa non riserva capacità presso il fornitore. Per attivare un percorso automatico a pagamento occorre prima includere la causa nella stessa transazione. La verifica del [percorso interattivo](../../../workstreams/44-implementation-plan/registro.md#quote-condivise) non autorizza quel percorso.

<a id="c22-06"></a>

## C22-06 · Esito incerto e rettifiche

| Evento | Movimento | Conseguenza |
|---|---|---|
| Invio escluso con prova | Liberare il massimo non usato, mantenere gli eventuali costi locali | Nessun consumo esterno artificiale. |
| Invio possibile e uso ignoto | Conservare la quota esposta separata dalla spesa certa | Nessuna seconda spesa dipendente, nessun saldo utente presentato come definitivo. |
| Risposta parziale con una voce già certa | Trasferire la parte certa al consumato, mantenere un limite prudente sul residuo non chiarito | Evitare di addebitare sia l’intero massimo sia la parte nota. |
| Prova completa entro la riserva | Regolare il consumo e liberare o riassegnare la differenza | Un tentativo scartato dal verificatore può avere costo pieno. |
| Consumo oltre riserva o ricevute incompatibili | Conservare il fatto e l’esposizione prudenziale, registrare lo scostamento e sospendere la via interessata | Mai ridurre il costo osservato al limite per far quadrare il saldo. Rivedere tariffa o misura. |
| Secondo arrivo della stessa ricevuta | Confrontare identità e contenuto normalizzato | Nessun secondo movimento. Una rettifica autentica ha distinto riferimento alla precedente. |
| Fattura aggregata senza correlazione puntuale | Riconciliare il totale per progetto e periodo. Conservare scarto non attribuito | Nessuna attribuzione arbitraria a una persona e nessuna liberazione immotivata del singolo tentativo. |

La [riconciliazione comune](raccordi.md#risorse) distingue le verifiche di stato, i tentativi del trasporto e l’eventuale elaborazione interna al servizio. Una ricevuta cumulativa sostitutiva e una voce incrementale richiedono operazioni diverse. In mancanza di semantica certa sospendere l’imputazione della differenza.

L’esito economico può passare da ignoto a parziale o definitivo. Non far regredire un esito definitivo per una notifica meno informativa. Scaduto il termine di riconciliazione, usare la procedura di eccezione autorizzata con responsabile, prova e motivo. Finché manca, l’esposizione irrisolta resta prudenzialmente coperta. Nessuna informazione sull’uso giustifica di per sé la ripubblicazione di contenuti revocati.

**Ricezione contabile interna di Home.** Prima di prendere i lock, il verificatore del canale autentica e normalizza la prova. A parità di fonte e riferimento, callback e interrogazione competono sullo stesso fatto. Confrontare ambito, invocazione, tentativo e riferimento del profilo storico prima di riconoscere anche un duplicato. Verificare l’intervallo di autorità con l’orologio del database all’ingresso e dopo le scritture. Scadenza o arretramento annullano l’intera transazione. Una rettifica richiede un riferimento proprio e il predecessore atteso. Solo dopo il commit distinguere in diagnosi movimento e riconsegna, senza identificativi. La ricezione non riabilita il lavoro. Il [ricevente firmato](../../../../apps/backend/src/dante/modules/chat/accounting_evidence.py) accetta documenti `home-accounting-v1` firmati ES256, fino a 8 KiB. La chiave pubblica, il suo identificativo, l’emittente, il progetto destinatario, la fonte contabile, il conto, lo scopo e la generazione provengono da una concessione autonoma dell’operatore. Nessun campo del documento sceglie la chiave o conferisce autorità. Verificare anche la finestra di emissione e scadenza, lo schema chiuso, il profilo e l’importo in `usd_nano`. La rotazione del firmatario mantiene stabile la fonte economica. L’operatore fornisce una lettura locale, corrente e senza attese della concessione anche dopo la scrittura. Il ritiro della concessione annulla la transazione. [Verifica sul candidato](../../../workstreams/44-implementation-plan/registro.md#prove-contabili-firmate).

**Eccezione a termine scaduto.** In [Home](../../../../apps/backend/src/dante/modules/chat/billing.py) il verificatore dedicato autentica la decisione fuori transazione. La conservazione del documento compete all’autorità emittente. Il termine attestato deve seguire o coincidere con la conclusione del tentativo. Il database deve averlo raggiunto. Richiedere i riferimenti di responsabile, motivo e prova e la testa esatta dei movimenti, anche quando assente. Solo una decisione monetaria finale su esposizione aperta può aggiungere un movimento. Un parziale più recente richiede nuova istruttoria. Una prova finale concorrente impedisce una seconda decisione. L'identità lega ambito, tentativo, invocazione, profilo, importo e riferimenti, senza copiare il documento nel registro. Rinnovare la validità della consegna non crea un nuovo fatto. Una correzione successiva cita il riferimento della decisione. Nessuna ripubblicazione o modifica dei contatori tecnici. La qualifica operativa dell’emittente e della custodia esterna rimane aperta.

### Esempio di riconciliazione completa

Ripresa dell’[esempio R10](https://github.com/MattiaRubino/dante/blob/f602a8008c619eae06ec21280ee90f9567961ee8/41-architettura-ai-dante.md#r10-costo). Con la convenzione inclusiva Terra, 6.000 token di ingresso di cui 4.096 letti da cache e 1.024 scritti, 880 ordinari e 800 di uscita danno `(880 + 204,8 + 1.280 + 4.000) / 1.000.000 = 0,0063648 USD`. Per una riserva iniziale da 0,032640 restano da liberare 0,0262752.

| Fase | Riserva libera del lavoro | Tentativo ancora esposto | Consumato certo | Totale impegnato |
|---|---:|---:|---:|---:|
| Ammissione | 0,032640 | 0 | 0 | 0,032640 |
| Trasferimento al tentativo | 0 | 0,032640 | 0 | 0,032640 |
| Timeout senza prova | 0 | 0,032640 | 0 | 0,032640 |
| Ricevuta valida tardiva e chiusura | 0 | 0 | 0,0063648 | 0,0063648 |
| Stessa ricevuta riconsegnata | 0 | 0 | 0,0063648 | 0,0063648 |

**Estratto di progetto.** Il [verificatore](../../../../apps/backend/src/dante/modules/chat/accounting_evidence.py) accetta lo scopo dedicato `statement` per un periodo già chiuso, con inizio incluso e fine esclusa. Confrontare in UTC anche i limiti del mandato durante l'ora ripetuta. Servono due impronte distinte, quella dell'inventario completo e quella delle attribuzioni temporali ordinate. Ogni posizione, anche fuori periodo, richiede il proprio istante di fatturazione attestato. Il tempo della quota interna non lo sostituisce.

Il [confronto per periodo](../../../../apps/backend/src/dante/modules/chat/project_statement.py) sottrae dal dichiarato il confermato e il saldo di apertura del periodo selezionato. Conservare lo scarto con il segno e distinguere riserve, esposizione, operazioni pendenti, contestazioni e profili illeggibili. Anche con scarto nullo rimangono necessarie le prove per tentativo. Nessuna imputazione automatica, liberazione di fondi o autorizzazione alla ripresa.

**Riscontro OpenAI.** Il [processo dell'operatore](../../../../apps/backend/tooling/openai_costs.py) usa [Costs](https://developers.openai.com/api/reference/resources/admin/subresources/organization/subresources/usage/methods/costs) per un solo progetto, raggruppato per progetto e per giornate UTC concluse. Accettare una sola riga esplicita per giornata e l'importo effettivo in USD. Ignorare il prezzo teorico di listino. Esigere copertura continua fino al termine escluso, importi esatti alla scala 9 e paginazione conclusa. Rifiutare cursori ripetuti, giorni mancanti, valuta diversa o risultati ambigui. Il riferimento vincola progetto, estremi e importi giornalieri ordinati. L'emittente indipendente deve includerlo nella prova firmata con le attribuzioni di periodo. Confrontare anche il progetto Dante, la fonte, gli estremi e il totale. Nessuna chiave amministrativa nel servizio Home.

<a id="c22-07"></a>

## C22-07 · Lavori lunghi, limiti e cambio di profilo

Per monitoraggi periodici dichiarare in ammissione intervallo, frequenza massima, numero di rivalutazioni o criterio di rinnovo, tetto aggregato, costo massimo di verifica e seguito finale. Non effettuare una chiamata al modello a ogni risveglio se basta confrontare una versione o un intervallo. Una stessa lettura può servire più bisogni soltanto se perimetro, freschezza e facoltà coincidono. Le quote di contatto restano distinte.

**Esempio.** Una richiesta di verificare ogni 15 minuti per due ore può produrre 8 controlli su una finestra semiaperta con prima verifica all’inizio e ultima a 105 minuti. Includere anche il punto finale porterebbe a 9. Formalizzare la convenzione prima di stimare. Con limite interno ipotetico di 3 unità per controllo e 5 per la pubblicazione, il primo massimo è 29 unità. Una proposta di riduzione a 4 verifiche cambia la copertura e richiede compatibilità col mandato. Un webhook può evitare lavoro solo se la copertura prevista resta veritiera.

Un aumento del piano apre nuove opzioni nei passi futuri idonei. Una riduzione non deve eliminare in silenzio un termine già accettato. Onorare l'impegno entro riserve ancora valide oppure rendere esplicita la limitazione prima che sia inutile reagire. Nessun rinnovo implicito oltre il perimetro. Revoche di sicurezza e divieti prevalgono comunque. Lettura dell’esito, arresto, rettifica delle facoltà e gestione della memoria non devono richiedere credito di inferenza.

**Incarico già confermato.** Distinguere il permesso di accettare nuovi incarichi dalla capacità di onorare quelli in corso. Alla presa e alla pubblicazione verificare ancora condizioni, fonti, diritti, cadenza, termine e copertura. L’esaurimento del credito di inferenza lascia accessibili ricevuta, arresto e seguito già coperto. Se viene meno la capacità necessaria, conservare l’esito di indisponibilità previsto. [Prove sui profili](../../../workstreams/44-implementation-plan/registro.md#continuita-profili).

**Griglia dei controlli.** Il [profilo di esecuzione](../../../../apps/backend/src/dante/modules/watches/authority.py) considera il controllo pendente già impegnato e aggiunge solo le posizioni successive strettamente anteriori al termine. Applicare separatamente il minimo fra limite vigente e originario a nodi, unità ed esami già consumati più quelli necessari. Una revisione non azzera i consumi. Rileggere la copertura prima di accedere alla disponibilità, nella verifica finale e attorno alla pubblicazione. Se manca, nessuna lettura protetta o nuova scheda, conservare l'esito ignoto dove il controllo è dovuto e l'indicazione di copertura ridotta. La ripresa non colma retroattivamente l'intervallo. Il monitoraggio dei piani mantiene la sua riserva distinta.

<a id="c22-08"></a>

## C22-08 · Migrazione del registro e riconciliazione aggregata

[Consolidamento · Passaggio da Home e riconciliazione delle rettifiche](incarichi-ricevute.md#passaggio)

Il candidato somma [gli addebiti dei turni](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/ledger.py#L75-L82), aggrega i [tentativi](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/chat/ledger.py#L99-L119) e conserva il massimo per casi irrisolti nel [calcolo della ricevuta](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/apps/backend/src/dante/modules/intelligence/application/attempts.py#L68-L89). Sommare turno più tentativi produrrebbe doppio conteggio. `reserved` storico è una misura del massimo prenotato. Per ricostruire l’esposizione corrente occorrono esito e regolazione.

1. Classificare turni preesistenti senza tentativi, con tentativi completi, incerti, in corso o con testo cancellato. Confrontare importo, unità, versione tariffaria, origine dell’autorità e stato. Non dedurre costo zero da una domanda cancellata.
2. Costruire in affiancamento il registro proposto con riferimento stabile alla sorgente. Se mancano elementi storici conservare un’apertura esplicita di saldo per ambito, senza fabbricare tentativi. Evitare di importare insieme il saldo e i dettagli che già lo costituiscono.
3. Far convergere saldi, esposizioni ignote, prenotazioni non utilizzate e periodi dopo nuove scritture e ricevute tardive. Il nuovo lettore può confrontare, senza consentire uscite.
4. Commutare l’ammissione con una versione di proprietà esclusiva, drenando le vecchie possibilità di dispatch. Consegnare le ricevute tardive al nuovo proprietario con la medesima identità. Per rollback serve rappresentabilità dei consumi fuori chat. Se manca, sospendere le nuove spese e correggere in avanti.
5. Il saldo tecnico non diventa automaticamente fattura. Un eventuale sistema esterno di misurazione riceve eventi deduplicati dal proprietario, con riconciliazione dei ritardi. Mai usarne il solo riepilogo asincrono come blocco sincrono di spesa.

**Rettifiche concorrenti.** Dopo la presa del lock rileggere il turno e gli altri tentativi anche quando sono già presenti nella sessione. Ricalcolare il riepilogo dai movimenti correnti. Per la copia ripristinata applicare la [procedura di isolamento](24-recupero.md#c24-05) sul medesimo progetto.

**Integrità della catena Home.** La prima posizione univoca di ogni tentativo vincola il proprietario. Ogni successore riferisce il precedente per account, persona, tentativo e posizione. Il [ricevente](../../../../apps/backend/src/dante/modules/chat/billing.py) verifica il contesto della prima posizione prima di riconoscere una ripetizione o scrivere. Il [lettore affiancato](../../../../apps/backend/src/dante/modules/chat/balance.py) limita anche l’ultima prova al proprietario del turno. Una prova estranea non conferma il pagamento. Una misurazione storica fuori scala resta da riconciliare. La [copia](24-recupero.md#c24-05) verifica tutta la catena e i contatori senza riaprire automaticamente le uscite.

**Base temporale della decisione.** Nella [riconciliazione di progetto](24-recupero.md#c24-05) mantenere distinti il termine del tentativo usato per giudicare la scadenza, l’istante di imputazione della quota e la registrazione dei singoli movimenti. Un rifiuto senza contatori può essere regolato da una prova tardiva pur restando un rifiuto. Il [confronto della copia](../../../workstreams/44-implementation-plan/registro.md#tempi-prove-contabili) controlla anche questa differenza senza modificare il saldo.

<a id="c22-09"></a>

## C22-09 · Misurazione e criteri di revisione

Per famiglia e configurazione confrontare almeno richieste ammissibili ricevute, rifiuti distinti per causa, tentativi, correzioni, costo certo, massima esposizione aperta, costo di servizio locale, completamenti qualificati e completamenti entro il termine. Evitare classifiche basate solo sui successi o sulla sola tariffa del modello. Se il denominatore è zero, la metrica è indisponibile.

- **Costo per risultato utile** pari al costo pertinente di tutti i tentativi e delle verifiche nel gruppo diviso i risultati che soddisfano la garanzia. Pubblicare intervallo prudenziale se ci sono importi irrisolti e distinguere i rifiuti corretti dalle mancate risposte.
- **Scarto di preventivo** per tariffa, configurazione e causa. Un limite superato richiede revisione della sicurezza del preventivo prima di ulteriori spese comparabili.
- **Costo di promessa mantenuta** per periodo, includendo controlli senza novità, osservazione, ripartenze e consegna. Per un monitoraggio senza occasione contare la copertura dovuta e ottenuta, non soltanto il numero di notifiche.
- **Spesa di qualità aggiuntiva** misurata sul guadagno della seconda analisi rispetto a una configurazione fissa equivalente, includendo latenza, casi peggiorati, salti di tariffa e lavoro evitato. Confrontare le stesse famiglie di richieste e i medesimi permessi.

**Calcolo interno.** Nel [confronto economico](../../../../apps/backend/src/dante/modules/intelligence/application/cost_report.py) accoppiare una volta ciascun caso fra due strategie, a famiglia e permessi identici. Separare regressioni, guadagni, lavoro in più e lavoro evitato. Per la differenza di costo sottrarre gli estremi opposti. Lo scarto dal preventivo comprende i costi locali e conserva sia sforamenti accertati sia rischi aperti. Nessuna promozione automatica.

Per ogni incarico e periodo aggregare una sola volta controlli, osservazione, ripartenze e consegna. Riusare le [classificazioni di servizio](../../../../apps/backend/src/dante/modules/intelligence/application/service_report.py) per le revisioni note alla data di lettura. Una promessa mantenuta richiede tutti gli stadi dovuti in tempo. Una pubblicazione non dovuta non annulla il controllo. L'estremo inferiore del costo unitario include tra i possibili adempimenti quelli ancora irrisolti. L'estremo superiore usa soltanto gli adempimenti certi. Con popolazione incompleta o nessun adempimento certo lasciare il rapporto indisponibile.

Il [confronto H18](../42-high-level-design/18-modelli.md) resta un precedente sintetico. Prezzi, piano commerciale, dimensioni dei limiti e scelta di modelli in produzione rimangono aperti. Il titolare non deve scegliere una tariffa per rendere possibile questo disegno.
