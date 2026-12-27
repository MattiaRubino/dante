# 50.3 · Comprensione, classificazione, estrazione e output vincolato

[Indice](README.md) · [Tecniche di addestramento](04-addestramento.md)

## 1. Scomporre l'errore prima di scegliere il modello

Consideriamo una richiesta inventata. «Stavo pensando di spostare solo il corso di inglese di venerdì. Prima fammi vedere cosa cambierebbe e se c'è posto dopo le sei. Non toccare la serie». Questa frase esercita la lettura del significato generale. La sua copertura nell'ingresso ristretto di Home va valutata separatamente.

| Livello | Informazione richiesta | Se fallisce |
|---|---|---|
| Modalità | Intenzione ipotetica e richiesta effettiva di anteprima e verifica | Verificare che il componente veda entrambe le parti e distingua discussione e azione |
| Entità | Corso di inglese, venerdì, dopo le sei | Conservare i riferimenti letterali. L'orario può richiedere chiarimento |
| Legame | Il venerdì delimita il corso, «dopo le sei» delimita la ricerca | Un elenco di date e orari non specifica questi rapporti |
| Portata | Singola occorrenza, sola anteprima, esclusione del resto della serie | Controllare perdita di «solo», «prima» e «non» |
| Risoluzione | Quale oggetto, quale data, quale fuso e versione | Lettura mirata dal dominio o chiarimento |
| Autorità ed esito | Nessuna modifica effettiva. Distinguere possibilità, simulazione e risultato verificato | Controllo applicativo, ricevuta e blocco degli effetti indebiti |

Una classificazione globale «spostamento» può essere corretta e tuttavia insufficiente. Distinguere classificazione del turno, classificazione dei segmenti, riconoscimento delle entità, collegamento fra segmenti, risoluzione di oggetti e autorizzazione.

## 2. Scelte per livello di complessità

| Alternativa | Segnale di apprendimento | Valore atteso | Condizione che la esclude |
|---|---|---|---|
| Regola nativa e vocabolario | Nessun peso appreso | Sintassi chiusa, codici e vincoli già determinati | Linguaggio con ambiguità non risolvibili dalla forma |
| Esempi sintetici nel prompt | Nessun aggiornamento pesi | Capire se manca una convenzione o un esempio di negazione | Esempi troppo costosi, instabili o non consentiti dal profilo |
| N-grammi di caratteri più classificatore lineare | Etichetta di classe su testo sintetico ammesso | Controllo CPU economico per varianti ortografiche, abbreviazioni e atti frequenti | Perdita della composizione, dipendenza da parole scorciatoia |
| Encoder congelato con testa addestrata | Vettore di frase e classe, eventuali più etichette | Quantificare quanto basti la rappresentazione esistente | Se serve attribuire condizioni a una parte specifica |
| [SetFit](https://huggingface.co/docs/setfit/index) | Coppie per affinare l'encoder, poi classificatore sui vettori | Poche famiglie per classe e semantica relativamente stabile | Classi sovrapposte senza etichette adeguate, necessità di estratti o di un grafo |
| [GLiNER2.5 Multi](https://huggingface.co/fastino/gliner2.5-multi-v1) | Etichette, porzioni di testo, attributi e relazioni | Provare prima le capacità già disponibili su IT/EN. Eventuale specializzazione mirata del componente che fallisce | Se i riferimenti sono già determinati o se un secondo generatore resta quasi sempre obbligatorio |
| [FunctionGemma 270M](https://huggingface.co/google/functiongemma-270m-it) | Richiesta, catalogo ristretto e chiamata simbolica o astensione rappresentabile | Compiti con numero piccolo di funzioni stabili e argomenti verificabili | Conversione che perde citazioni, portata, astensione, correzioni o vincoli |
| Generatore istruito e schema | Vista, contratto e struttura attesa | Più atti, legami e condizioni componibili | Semplice riproduzione di una struttura già determinata |

### Classificatore o estrattore

Un primo controllo su n-grammi deve usare vocabolario e statistiche costruiti soltanto sul sottoinsieme di apprendimento. Confrontare separatamente scrittura corretta, errori, lingua mista e parole non viste. Se una classe si riconosce dalla lunghezza del testo o da un prefisso aggiunto dal generatore, la diagnosi deve emergere prima della specializzazione.

Con SetFit si formano coppie di esempi e si adegua lo spazio delle rappresentazioni. Un insieme di 20 esempi può generare 190 coppie non ordinate distinte. Rimangono 20 osservazioni originali, eventualmente ancora meno famiglie indipendenti. Separare le radici prima di formare le coppie. Confrontare la sola testa sullo stesso encoder congelato e poi la fase contrastiva per stimare il contributo di quest'ultima. [L'articolo SetFit](https://arxiv.org/abs/2209.11055) non stabilisce un minimo di esempi per le classi Dante.

Per un estrattore misurare porzioni esatte, tipologia, collegamenti, origine e portata congiunta. Conservare il testo sintetico originale e la corrispondenza fra posizioni in caratteri, byte e token. Apostrofi tipografici, accenti composti e simboli possono spostare gli intervalli. Un segmento riconosciuto dopo normalizzazione va riportato alla vista originale prima della validazione. Se il riferimento è ambiguo, il modello non sceglie arbitrariamente la prima occorrenza.

### Quando un modello compatto si può astenere

Su sviluppo distinto dall'apprendimento costruire una curva fra copertura e rischio per classe e lingua. Per una soglia t misurare quante richieste ottengono una previsione utilizzabile e quante di quelle sono errate. Registrare anche l'esito finale di quelle rinviate al percorso ordinario. La softmax massima, la distanza tra i primi due punteggi e una dichiarazione di sicurezza generata dal modello non garantiscono affidabilità. Cambiare lingua, classe o versione può richiedere una nuova calibrazione.

Un modello che si astiene sul 90% delle richieste potrebbe comunque avere senso se il restante 10% rappresenta una parte consistente del costo e l'inferenza preliminare è molto economica. La stessa scelta può peggiorare la latenza se ogni richiesta paga prima uno specialista e poi il percorso completo. Stabilire prima se l'astensione può portare a una domanda, a un comportamento nativo o a un altro modello già ammesso per quei dati.

## 3. Adattare le proposte ai tre contratti reali

Fonte comune [schemi](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/interpretation_profiles.py), [preparazione](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/interpretation.py) e [controllo di copertura](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/apps/backend/src/dante/modules/intelligence/application/interpretation_routes.py#L99-L136).

| Profilo | Contrasto minimo da mantenere | Strada più economica da esaminare | Motivo per fermare l'adattamento |
|---|---|---|---|
| `availability_watch_v1` | Controllare oggi, ricontrollare sotto condizione, pubblicare con limite, non spostare | Proposta ideale dai segmenti, confronto con estrazione vincolata di ruolo e `applies_to` | Condizione assente nella vista o ambito già noto dal server |
| `single_move_interpretation_v1` | Oggetto e nuova ora, singola occorrenza, condizione di spazio, protezione serie, anteprima e seguito separati | Modello congelato con vincoli e prove in coppie minime. Verificare la precedenza del ramo nativo | Errore di risoluzione o di revisione. Inammissibile salvare il caso attraverso una modifica diretta |
| `memory_claim_v1` | Dichiarazione attribuibile contro discorso riportato, domanda, rettifica ed eccezione | Controllo deterministico della proiezione corrente. Valutare l'estrazione libera come capacità separata e futura | Il percorso ammesso richiede una sola preferenza dichiarata senza legami. Lo schema generale accetta forme ulteriori che la via attuale respinge |

La riduzione di autorità recuperata dal server per un'anteprima indipendente omessa deve comparire come recupero conservativo. Etichettare corretta la proposta incompleta insegnerebbe al modello che quel vincolo è superfluo.

### FunctionGemma e il rischio di perdere semantica nel formato

Google riporta nella propria [valutazione Mobile Actions](https://deepmind.google/models/gemma/functiongemma/) un passaggio dal 58% all'85% con specializzazione, pari a 27 punti percentuali su quel compito. La [guida tecnica](https://ai.google.dev/gemma/docs/functiongemma/finetuning-with-functiongemma) descrive un percorso dedicato. Il precedente [laboratorio Dante](../48-models-and-specialization/03-modelli.md) osservò che correggere il token di arresto risolveva ripetizioni, mentre la correzione della città restava problematica. Prima verificare il protocollo, poi il significato.

Una conversione ammissibile a fini di studio è una funzione simbolica che descrive la proposta, con riferimenti locali, ruoli e ambiti. Non darle accesso alle API applicative. Prima di addestrare verificare se si può fare il viaggio di andata e ritorno, struttura di riferimento → rappresentazione della funzione → stessa struttura semantica. Verificare anche la risposta senza azione. Se due proposte incompatibili producono la stessa chiamata semplificata, il confronto è viziato già prima della generazione. Se invece l'involucro della funzione replica interamente il JSON attuale, misurare se esiste un risparmio reale.

## 4. La generazione vincolata può evitare l'addestramento

Un decodificatore può escludere token incompatibili con la grammatica del formato. La [guida alle grammatiche di llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md) descrive la conversione di un sottoinsieme di JSON Schema. Una grammatica sul campionamento e una descrizione del compito visibile al modello hanno funzioni diverse. Verificare per ogni motore quali vincoli siano effettivamente tradotti e come siano comunicati i campi. Un vincolo ignorato in conversione richiede controllo esplicito o esclusione della configurazione.

| Controllo | Dove applicarlo |
|---|---|
| Chiavi previste, tipi ed enumerazioni | Decodifica se supportata più validazione integrale lato server |
| Documento unico completo, chiavi duplicate, limiti, troncamento e stato terminale | Lettura rigorosa del risultato prima di interpretarlo |
| Estratti letterali presenti una sola volta nel segmento, posizione e revisione | Confronto con la vista effettiva conservata dal server |
| Associazione fra campi, riferimenti locali, assenza di cicli, completezza e ambito | Verificatore semantico del profilo |
| Identità reale, destinatario, persistenza, riesame e autorità | Proprietario dell'operazione e controlli applicativi |

Il rischio di una grammatica troppo stretta è obbligare una scelta quando l'informazione è insufficiente. Se l'astensione non è rappresentabile nello schema, conservarla come esito esterno previsto dal contratto. Nessun campo nuovo iniettato nel profilo operativo. Uno [studio sull'effetto dei vincoli di formato](https://arxiv.org/abs/2408.02442) motiva la misura separata di semantica e conformità. Un aumento del JSON valido non è una dimostrazione di maggiore comprensione.

**Ordine del confronto.** A parità di vista valutare riferimento qualificato, base congelata con protocollo corretto, stessa base con decodifica vincolata, eventuali esempi di sviluppo e infine eventuale adattatore. Contare i casi diventati formalmente validi ma semanticamente sbagliati. Se il problema si esaurisce nel formato, fermarsi prima di modificare i pesi.
