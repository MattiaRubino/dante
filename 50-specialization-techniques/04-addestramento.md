# 50.4 · SFT, LoRA, QLoRA e sostenibilità sul PC di sviluppo

[Indice](README.md) · [Distillazione e selezione dei modelli](05-distillazione.md)

## 1. Separare obiettivo, parametri e formato

La domanda «LoRA o fine-tuning?» mette sullo stesso piano scelte diverse. Il fine-tuning è la famiglia di interventi. Una possibile combinazione per Dante è apprendimento supervisionato su risposte corrette, aggiornamento di piccole matrici LoRA, base congelata in BF16 e successiva qualificazione di una copia per inferenza.

| Asse | Opzioni | Decisione che governa |
|---|---|---|
| Obiettivo | SFT su esempi corretti, contrastivo, ranking, imitazione del docente, preferenze, ricompensa | Quale errore corregge il segnale di apprendimento |
| Parametri | Sola testa, prefissi, LoRA, blocchi selezionati, intera base | Capacità di modifica, costo di aggiornamento e rischio di interferenza |
| Precisione durante il training | Base BF16/FP16, base quantizzata con calcolo a precisione superiore, stati dell'ottimizzatore separati | Consumo, stabilità e compatibilità dei kernel |
| Artefatto servito | Base più adattatore, copia fusa, copia quantizzata, formato specifico del motore | Costo di esecuzione, riproducibilità, portabilità e ritorno di versione |

Conservare distinti anche i checkpoint di partenza. Un modello già istruito ha appreso convenzioni di interazione e di arresto. Per un primo compito di proposta testuale partirei dal checkpoint istruito qualificabile più vicino all'interfaccia. La base preaddestrata priva di istruzioni richiederebbe di insegnare anche tali convenzioni.

## 2. Come impostare il supervisionato

Un caso di SFT per Dante contiene la vista autorizzata effettiva, istruzioni di profilo e risposta di riferimento verificata. La funzione obiettivo minimizza la media del logaritmo negativo della probabilità dei token bersaglio, dati l'ingresso e il prefisso della risposta corretta. In esecuzione il modello vede invece le proprie scelte precedenti. Una perdita bassa non dimostra che chiuda correttamente un oggetto o gestisca un errore iniziale.

1. Preparare separatamente dati privati del verificatore, testo visibile e bersaglio. Mai formare un unico campo con motivazione, stato del database, decisioni future e output. Conservare identificatori locali senza indizi sulla classe.
2. Rendere deterministica la rappresentazione delle risposte equivalenti per ridurre varianza inutile. Valutare poi l'equivalenza attraverso il parser e le regole del contratto. Non alterare l'ordine quando esso determina priorità o significato.
3. Applicare il [template esatto del tokenizer](https://huggingface.co/docs/transformers/chat_templating). Verificare un solo inizio e fine dove previsti, token di controllo, eventuale modalità di ragionamento e conclusione della proposta. L'addestramento di una risposta completa e la preparazione di un prefisso da completare hanno confini diversi.
4. Su dati domanda–risposta limitare la perdita alla risposta attesa. Su conversazioni controllare la maschera dei messaggi assistant. Le [regole TRL](https://huggingface.co/docs/trl/chat_templates) richiedono un template capace di indicare i token generati per la modalità dedicata. Verificare gli indici su un esempio decodificato, incluse virgolette, delimitatori e stop. Se vi sono turni assistant precedenti controllare se si intende supervisionarli davvero.
5. Scartare o ricostruire gli esempi troncati che perderebbero una clausola o la terminazione. Se si concatenano esempi per efficienza, verificare separazione dell'attenzione, posizioni, etichette ignorate e fine di ogni esempio. Iniziare senza concatenazione per isolare i difetti.
6. Registrare token supervisionati per lingua e famiglia. Una risposta lunga o molte parafrasi non devono dominare accidentalmente la perdita. Decidere se pesare per token, domanda o radice e riportare entrambe le coperture. Per l'accumulo normalizzare in modo coerente fra micro-lotti di lunghezze differenti.
7. Scegliere il checkpoint su un insieme di sviluppo separato, con generazione libera entro lo schema reale e controllo dello stato applicativo. Verificare anche la base congelata con lo stesso protocollo. Le regressioni critiche prevalgono sulla diminuzione della perdita.

**Cosa deve imparare.** La differenza fra una lettura e un incarico, fra una citazione e una dichiarazione, fra un'anteprima e una modifica, quando tali differenze sono visibili. Nomi degli utenti, chiavi del database, stato reale delle attività, schemi interni non previsti dal profilo e decisioni di accesso non sono bersagli supervisionati.

## 3. Tecniche di aggiornamento

| Metodo | Meccanismo e vantaggio | Costo o limite | Indicazione per Dante |
|---|---|---|---|
| Testa dedicata | Bloccare l'encoder, addestrare la sola proiezione verso classi o punteggi | Non crea automaticamente rappresentazioni mancanti | Prima alternativa per classi stabili |
| [Prompt tuning](https://arxiv.org/abs/2104.08691) e [prefix tuning](https://arxiv.org/abs/2101.00190) | Vettori appresi in ingresso o prefissi negli strati, base immutata | Supporto del runtime, consumo di contesto, vincolo forte alla base | Riserva se serve grande varietà di compiti e costo per adattatore minimo |
| [LoRA](https://arxiv.org/abs/2106.09685) | Piccole matrici di aggiornamento a rango ridotto su livelli scelti | Costo di attivazioni, selezione dei moduli e compatibilità del motore | Prima via generativa da considerare se il congelato fallisce |
| [QLoRA](https://arxiv.org/abs/2305.14314) | Base congelata quantizzata, gradienti sugli adattatori, tecniche come NF4 e doppia quantizzazione | Errore di quantizzazione dipendente dalla famiglia, metadati e moduli a precisione piena | Condizionata a modello e qualità finale |
| [rsLoRA](https://arxiv.org/abs/2312.03732) | Scala con la radice del rango anziché con il rango nella forma convenzionale | Cambia la scala effettiva e quindi il confronto | Solo se aumentare il rango è motivato |
| [DoRA](https://arxiv.org/abs/2402.09353) | Separa magnitudine e direzione degli aggiornamenti | Maggiore complessità, supporto di fusione ed esportazione da verificare | Riserva dopo aver escluso limiti di dati e moduli |
| Blocchi selezionati o fine-tuning completo | Aggiornamento diretto di una parte o di tutti i pesi | Più memoria, costo di salvataggio, regressioni ed effetto su altri usi | Considerare su un modello molto piccolo se il problema giustifica il costo |
| [Continuazione del preaddestramento](https://aclanthology.org/2020.acl-main.740/) | Apprendere una distribuzione linguistica di dominio con grandi collezioni | Non fornisce direttamente una politica di azione corretta, richiede dati pertinenti e verifiche trasversali | Esclusa oggi, come un modello costruito da zero |

### Perché le pubblicazioni sembrano divergere

[LoRA Learns Less and Forgets Less](https://arxiv.org/abs/2405.09673) trova in alcune configurazioni un divario nell'apprendimento e una migliore conservazione delle capacità pregresse. [LoRA Without Regret](https://thinkingmachines.ai/blog/lora/) mostra condizioni in cui adattamento ben configurato e aggiornamento completo si avvicinano e discute sensibilità al lotto, al rango e al tasso di apprendimento. Le differenze di dati, architettura e distanza dal compito originale impediscono una graduatoria universale.

Per Dante effettuare due confronti distinti se in futuro serviranno. Primo, a risorse fissate, quale tecnica raggiunge prima la qualità utile. Secondo, a dati uguali e con taratura adeguata per ciascuna tecnica, qual è il miglior risultato sostenibile. Riutilizzare senza controllo il tasso di apprendimento del fine-tuning completo per LoRA può penalizzarla. Rilasciare soltanto il risultato migliore dopo molte prove senza riportare il costo della ricerca penalizza la stima economica.

## 4. Quanto pesa davvero un adattatore

Per una matrice congelata W con dimensioni uscita × ingresso, LoRA usa `W + scala × B × A`. Con rango r si aggiungono `r × (ingresso + uscita)` parametri invece di modificare tutto il prodotto. La scala convenzionale è `alpha / r`. Contare i moduli effettivamente agganciati. I nomi delle proiezioni cambiano fra famiglie.

Esempio calcolabile dai file di configurazione di [Qwen3.5 2B](https://huggingface.co/Qwen/Qwen3.5-2B/blob/main/config.json) e [4B](https://huggingface.co/Qwen/Qwen3.5-4B/blob/main/config.json) e dal [modello Transformers](https://github.com/huggingface/transformers/blob/main/src/transformers/models/qwen3_5/modeling_qwen3_5.py). Ipotesi illustrativa, soltanto le tre proiezioni `gate_proj`, `up_proj` e `down_proj` del blocco feed-forward di ogni strato testuale, rango 8 uniforme, nessun bias aggiuntivo, nessuna testa salvata. Esclusi gli altri moduli.

| Base | Strati testuali | Dimensioni | Parametri LoRA | Soli pesi BF16 | Esempio a 16 byte per parametro addestrato |
|---|---:|---|---:|---:|---:|
| Qwen3.5 2B | 24 | 2.048 ↔ 6.144 | 4.718.592 | 9 MiB | 72 MiB |
| Qwen3.5 4B | 32 | 2.560 ↔ 9.216 | 9.043.968 | 17,25 MiB | 138 MiB |

Calcolo per il 2B, `24 × 3 × 8 × (2.048 + 6.144)`. La colonna a 16 byte assume pesi e gradienti a due byte, copia principale a quattro byte e due momenti a quattro byte. L'implementazione può usare un'altra contabilità. Nessuna colonna include la base, le attivazioni, i temporanei o l'allocatore. Rango 16 raddoppia questi soli termini. Salvare accidentalmente anche la grande testa lessicale cambia completamente il conto.

**Particolarità Qwen3.5.** Nelle configurazioni considerate l'attenzione completa si alterna a quella lineare, con un blocco completo ogni quattro. Un elenco di target preso da un decoder classico può toccare soltanto una parte degli strati. Prima di scegliere i moduli stampare nel futuro laboratorio percorsi, forme, tipo, conteggio per famiglia, parametri addestrabili e quota totale. Distinguere le proiezioni lineari dell'attenzione, quelle dell'attenzione completa e il feed-forward condiviso come classe di moduli. Evitare che la selezione automatica di tutti i moduli lineari coinvolga anche il ramo visivo o altri elementi fuori obiettivo. La tabella è una base di calcolo, non una scelta ottima di strati.

## 5. Il collo di bottiglia può essere la perdita sui token

Con vocabolario testuale di 248.320 voci, micro-lotto di una sequenza da 2.048 posizioni e logit BF16, il solo tensore pieno dei punteggi occuperebbe `1 × 2.048 × 248.320 × 2 / 1.048.576 = 970 MiB`. In FP32 ne occuperebbe 1.940. La cifra vale se il tensore viene materializzato integralmente. Non sommarla automaticamente alle stime dei framework che già evitano o includono quel picco.

Per risposte brevi con ingresso lungo, verificare se il calcolo della testa può saltare posizioni escluse e processare blocchi di token. Ignorare le etichette del prompt nel calcolo finale non garantisce da solo che i logit del prompt non siano stati allocati. [TRL documenta la riduzione per blocchi](https://huggingface.co/docs/trl/v1.7.0/en/reducing_memory_usage) e [Apple Cut Cross-Entropy](https://github.com/apple-aiml-research/ml-cross-entropy) offre un approccio affine. Controllare il comportamento della versione fissata, perché i nomi delle opzioni cambiano. Prima di adottare un kernel alternativo verificare allineamento dei target, stabilità numerica e confronto con la perdita di riferimento.

L'ordine di riduzione del consumo che proporrei è rimuovere i rami inutilizzati quando supportato, limitare la lunghezza senza perdere prove, usare micro-lotto uno, controllare la perdita e il padding, applicare ricalcolo delle attivazioni e accumulo, poi valutare precisione e ottimizzatore alternativi. Il ricalcolo costa tempo. L'accumulo non riduce la memoria di una singola sequenza troppo grande. L'offload su CPU è una soluzione di capacità da misurare anche per traffico e tempo, non memoria GPU aggiuntiva gratuita.

## 6. PC di sviluppo con 8 GB di VRAM e 32 GB di RAM

Le guide usano GB, le grandezze binarie calcolate sopra usano MiB. Il PC serve allo sviluppo. Le scelte di esercizio sul server e la concorrenza rimangono nel 53.

| Candidato | Informazione pubblicata | Valutazione per Dante |
|---|---|---|
| Qwen3.5 0.8B | Unsloth stima circa 3 GB con LoRA BF16 | Controllo di fattibilità economico solo se ha senso sondare un modello ancora più piccolo |
| Qwen3.5 2B | Circa 5 GB con LoRA BF16 nella guida Unsloth | Primo candidato generativo per una prova di fattibilità locale autorizzata. Misurare il vero picco |
| Qwen3.5 4B | Circa 10 GB con LoRA BF16 nella stessa guida | Tenere come riferimento congelato. La stima supera il dispositivo locale |
| Gemma 4 E2B | Google riporta circa 7 GB QLoRA a 2.048 token e circa 32 GB per l'aggiornamento completo | Alternativa con margine ridotto. Verificare la configurazione prima di promettere eseguibilità |
| FunctionGemma 270M | Famiglia molto più piccola, protocollo specifico | Valutare soltanto dopo la prova di equivalenza semantica del formato |

[Unsloth per Qwen3.5](https://unsloth.ai/docs/models/qwen3.5/fine-tune) sconsiglia il training QLoRA a quattro bit per questa famiglia per le differenze introdotte dalla quantizzazione. È una raccomandazione del framework, senza un divieto generale né una prova comparativa su Dante. La confermo come motivo per privilegiare il 2B BF16 già indicato nel 48. Una diversa via a quattro bit richiederebbe confronto sia con la base quantizzata senza adattatore sia con la base di riferimento.

Per [Gemma 4 E2B](https://huggingface.co/google/gemma-4-E2B-it) la sigla indica circa 2,3 miliardi di parametri effettivi e circa 5,1 miliardi con gli embedding. Le [stime di addestramento](https://gemma.ai/tuning/) e le [indicazioni di memoria combinata per GGUF](https://github.com/google-gemma/docs/blob/main/docs/deployment/unsloth.md) descrivono impieghi diversi. Le tabelle di embedding per strato meritano attenzione specifica. [La guida Gemma](https://gemma.ai/tuning/best-practices/) suggerisce di mantenerle congelate nell'adattamento leggero.

**Criterio di fattibilità futuro.** Misurare caricamento, prima compilazione, primo passaggio, backward, primo aggiornamento completo, valutazione generativa e salvataggio. Riportare picco allocato e riservato da PyTorch, consumo visto dal dispositivo, RAM del processo, lunghezza massima effettiva, throughput e tempo totale. I [contatori dell'allocatore](https://docs.pytorch.org/docs/main/notes/cuda.html) descrivono grandezze differenti. Uno stato dell'ottimizzatore inizializzato al primo aggiornamento può far fallire una prova che aveva completato il forward. Nessuna misura sul PC è stata effettuata qui.
