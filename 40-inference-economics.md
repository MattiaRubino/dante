# 40 · Economia dell'inferenza, dalla singola risposta al sistema

21 dicembre 2026 · Studio comparativo esterno e lettura statica · [Indice](README.md) · Nessuna esecuzione o scelta di prodotto


Il denominatore più informativo è il risultato utile. Una risposta da pochi token può richiedere un router, due letture, migliaia di token di contesto, un tentativo scartato e una seconda generazione. Un assistente locale può avere un costo marginale basso e un'attesa lunga al primo turno. Le due situazioni richiedono contabilità diverse.

## 1. Dove si spende tempo

Prima della generazione possono esserci classificazione, recupero, rete, attesa in coda, caricamento dei pesi e lettura del prompt, detta prefill. Poi il decode genera i token successivi. Il tempo al primo token (TTFT) include l'attesa iniziale secondo il punto di osservazione. L'intervallo tra token (ITL) descrive la fluidità successiva. Il tempo al primo contenuto utile può essere molto maggiore del TTFT se il primo output è una chiamata interna.

In una singola generazione senza interruzioni il tempo approssimativo è TTFT + (token emessi − 1) × ITL medio. Per più fasi conta il percorso critico. Due letture parallele indipendenti richiedono almeno il tempo della più lenta, a cui si aggiungono coordinamento e sintesi. Il costo economico include entrambe. Una risposta in streaming può sembrare pronta prima, ma una conferma di modifica deve aspettare la prova dell'effetto.

| Sintomo | Collo di bottiglia plausibile | Leva pertinente | Cosa può peggiorare |
|---|---|---|---|
| Primo turno lento dopo inattività | pesi da caricare o coda | residenza, modello più piccolo | memoria occupata a riposo |
| Molti documenti, risposta corta | prefill | selezione, riuso prefisso | perdita di dettagli |
| Primo token rapido, testo lento | decode | meno output, kernel adatti, speculazione | overhead di verifica |
| Degrado con più conversazioni | KV e pianificazione | paginazione, batching e budget | attesa individuale |
| Costi alti su richieste brevi | catena di chiamate e ripetizioni | uscita anticipata, contesto condiviso | meno controlli se rimossi senza criterio |
| Risposte rapide ma obsolete | riuso di risultati mutevoli | scadenza, invalidazione e nuova lettura | più richieste alla fonte |

## 2. Quattro forme di riuso

**Prompt caching commerciale.** Si riutilizza lavoro relativo a un prefisso. [OpenAI](https://developers.openai.com/api/docs/guides/prompt-caching) documenta regole che dipendono anche dal modello e dalla posizione delle istruzioni. Nelle generazioni indicate dalla guida a partire da GPT-6.2 le istruzioni di primo livello sono collocate dopo l'input. Non basta ragionare sull'ordine delle proprietà JSON inviato dal client. Contano sequenza effettiva, soglie, durata, instradamento e token che il fornitore dichiara di aver riutilizzato. Una nuova sessione può avere un prefisso uguale e una vecchia sessione può perderlo cambiando il primo strumento.

[Anthropic](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) distingue nel regime ordinario scrittura a cinque minuti a 1,25 volte il prezzo base, scrittura a un'ora a 2 volte e lettura a 0,1 volte, con eccezioni per modello. Per un blocco eleggibile di costo base B e n utilizzi totali prima della perdita, il costo è B × [w + (n − 1)r]. Senza cache è nB. Il vantaggio richiede n > (w − r)/(1 − r). Con i coefficienti indicati bastano due utilizzi totali per la durata breve, tre per quella lunga. A due utilizzi la lunga costa 2,1B, più dei 2B ordinari. Se ogni accesso manca la cache e riscrive il blocco, il sovrapprezzo si ripete. Il calcolo riguarda solo il blocco comune ed esclude suffissi, risposte e differenze di tariffazione.

**KV cache della sequenza.** Durante la generazione il motore conserva chiavi e valori dell'attenzione dei token già elaborati. Questo evita di ricalcolare tutta la storia a ogni passo. Rimane il lavoro per consultarla. [Transformers](https://huggingface.co/docs/transformers/kv_cache) confronta strategie dinamiche, statiche, con scaricamento in RAM e quantizzate. Preallocare può favorire alcune ottimizzazioni e occupare spazio inutilizzato. Trasferire dati alla CPU libera VRAM al prezzo di traffico e sincronizzazione.

**Condivisione dei prefissi tra richieste.** [vLLM APC](https://docs.vllm.ai/en/v0.35.0/features/automatic_prefix_caching/) riduce il prefill del tratto condiviso. Generare una lunga risposta nuova continua a costare. Nel [gestore KV](https://github.com/vllm-project/vllm/blob/8cd19a63a633757e18c60091d4e7573e7bfcfb31/vllm/v1/core/kv_cache_manager.py#L335-L377) anche una corrispondenza completa lascia lavoro per ottenere i logit successivi. [Il calcolo delle chiavi](https://github.com/vllm-project/vllm/blob/8cd19a63a633757e18c60091d4e7573e7bfcfb31/vllm/v1/core/kv_cache_utils.py#L695-L708) contempla un sale per separare riusi. [SGLang](https://arxiv.org/abs/2312.07104) organizza prefissi comuni in un albero radix. Nel [codice RadixCache](https://github.com/sgl-project/sglang/blob/21a0050bd8227b5a9421c052069563f2742c7bf1/python/sglang/srt/mem_cache/radix_cache.py) riferimenti e politiche di espulsione influenzano ciò che resta riutilizzabile. Conservare un prefisso poco usato sottrae memoria ad altre sequenze. Il riuso fisico dipende dalla compatibilità di pesi, rappresentazione, token e runtime.

**Cache semantica delle risposte.** [RedisVL](https://redis.io/docs/latest/develop/ai/redisvl/api/cache/) espone distanza e filtri. Qui si rischia di riutilizzare direttamente una conclusione. «Sono libero venerdì?» e «Sono libero venerdì prossimo?» possono essere molto vicine e riferirsi a settimane diverse. Anche una frase identica cambia significato dopo mezzanotte, un nuovo evento o la revoca di un permesso. Identità, fuso, data risolta, versione delle fonti e perimetro di accesso sono dimensioni distinte. Per materiale stabile può valere la pena recuperare una spiegazione. Per la disponibilità conviene riusare al massimo il metodo di interrogazione e rileggere i dati. Una vecchia ricevuta non autorizza una nuova operazione.

## 3. Contabilità della memoria su una GPU da 8 GB

Esempio teorico per orientarsi sul portatile indicato, RTX 5070 Laptop con 8 GB di VRAM, 32 GB di RAM e WSL. Non sono disponibili misure di memoria libera, limiti energetici o prestazioni del dispositivo. Per confrontare grandezze si usa 1 GiB = 2³⁰ byte. La capacità commerciale non equivale a memoria interamente assegnabile a un processo.

Per un trasformatore con attenzione GQA uniforme, chiavi e valori di pari dimensione, senza finestra scorrevole o compressione, il costo KV per token per sequenza è 2 × strati × teste KV × dimensione della testa × byte per elemento. Con 32 strati, 8 teste KV, dimensione 128 e 2 byte si ottengono 131.072 byte, ovvero 128 KiB per token. Contano le teste KV, non tutte le teste delle query. Vanno inclusi anche i token prodotti.

| Token effettivamente conservati | KV a 2 byte | KV ideale a 1 byte | Pesi ideali 8 miliardi a 4 bit + KV a 2 byte |
|---|---:|---:|---:|
| 2.048 | 0,25 GiB | 0,125 GiB | 3,98 GiB |
| 8.192 | 1 GiB | 0,5 GiB | 4,73 GiB |
| 16.384 | 2 GiB | 1 GiB | 5,73 GiB |
| 32.768 | 4 GiB | 2 GiB | 7,73 GiB |
| 65.536 | 8 GiB | 4 GiB | 11,73 GiB |

Gli 8 miliardi a 4 bit occupano idealmente 4 miliardi di byte, circa 3,73 GiB. La tabella somma due componenti minime ipotetiche. Mancano scale, tensori in precisione superiore, buffer temporanei, attivazioni, grafi, allocatore, driver, uso grafico e altri processi. A 32.768 token resterebbero appena 0,27 GiB anche assumendo 8 GiB interamente disponibili. Non si può dichiarare quella configurazione utilizzabile. Quattro conversazioni indipendenti da 8.192 token richiedono lo stesso KV teorico di una da 32.768, salvo condivisioni e arrotondamenti. I pesi di un'unica istanza si contano una volta.

La [matrice di supporto vLLM](https://docs.vllm.ai/en/latest/features/quantization/) distingue formati e hardware. Quantizzare i pesi riduce il volume del modello. [Quantizzare il KV](https://docs.vllm.ai/en/latest/features/quantization/quantized_kvcache/) agisce invece sul termine che cresce con la lunghezza, con proprie scale e requisiti. Il beneficio di velocità dipende dai kernel disponibili, dalla dequantizzazione e dal rapporto fra calcolo e banda. Un file piccolo da scaricare non basta a stimare la memoria durante l'esecuzione.

Nel server [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/7eac9b583139229f67dffd2c5d50f007d6ced695/tools/server/README.md#L71-L92) compaiono controlli distinti per collocare strati su GPU, adattare la configurazione alla memoria e scegliere tipi K/V. La documentazione sulle [richieste parallele e cache](https://github.com/ggml-org/llama.cpp/blob/7eac9b583139229f67dffd2c5d50f007d6ced695/tools/server/README.md#L170-L184) e il [contesto del server](https://github.com/ggml-org/llama.cpp/blob/7eac9b583139229f67dffd2c5d50f007d6ced695/tools/server/server-context.cpp) mostrano il ruolo degli slot. Mantenere un modello pronto riduce il caricamento a freddo. Alternarne due che non entrano insieme può provocare continui spostamenti di pesi, annullando il risparmio del router. La RAM di sistema può contenere dati e parti del modello con costi di accesso diversi dalla VRAM. WSL aggiunge vincoli di memoria dell'ambiente e condivisione delle risorse con il sistema ospite.

## 4. Aumentare il lavoro servito oppure accelerare una sola risposta

[PagedAttention](https://arxiv.org/abs/2309.06180) organizza il KV in blocchi allocabili senza richiedere un intervallo fisico contiguo per ogni sequenza. Riduce sprechi e facilita la condivisione. Rimangono frammenti nell'ultimo blocco e metadati. Il continuous batching permette di aggiungere richieste mentre altre terminano. Nello [scheduler vLLM](https://github.com/vllm-project/vllm/blob/8cd19a63a633757e18c60091d4e7573e7bfcfb31/vllm/v1/core/sched/scheduler.py#L824-L1050) entrano in gioco budget di token, risorse disponibili e possibile sospensione di lavori. Se la memoria manca, ricalcolare lavoro sospeso può far crescere la latenza di coda.

[Sarathi-Serve](https://arxiv.org/abs/2403.02310) studia la divisione di prefill lunghi in porzioni per farli convivere con decode già in corso. Blocchi grandi possono migliorare l'utilizzo del dispositivo e ritardare chi sta ricevendo testo. Blocchi piccoli aumentano i passaggi di coordinamento. Con un utente singolo e nessuna coda il vantaggio tipico di un servizio condiviso è molto meno rilevante.

[Speculative decoding](https://arxiv.org/abs/2211.17192) usa un modello o meccanismo economico per proporre token che il modello principale verifica in gruppo. Nel metodo di campionamento esatto, dati target p e proponente q, un token proposto con q positivo viene accettato con probabilità min(1,p/q). Al primo rifiuto si campiona dalla massa residua positiva normalizzata di p − q e si scartano le proposte successive dipendenti dal token rifiutato. Quando tutte passano si può produrre anche il token seguente. La correzione è essenziale alla garanzia distributiva del metodo. Accettare per somiglianza testuale ha proprietà diverse.

Il vantaggio dipende dai token confermati per ciclo rispetto a proposta, verifica e memoria supplementare. [La guida vLLM](https://docs.vllm.ai/en/stable/features/speculative_decoding/) discute in particolare carichi medio-bassi. Se il secondo modello sottrae spazio al KV o propone male in italiano, la convenienza può sparire. La verifica speculativa confronta distribuzioni di token. Non controlla che un appuntamento esista.

## 5. Perché i grandi sistemi hanno leve diverse

[DeepSeek-V3](https://arxiv.org/abs/2412.19437) dichiara 671 miliardi di parametri totali e 37 miliardi attivati per token. Il routing MoE seleziona esperti interni durante il calcolo. Gli esperti non selezionati per un token possono servire al successivo e devono essere reperibili. Il numero attivo non è la dimensione del modello da tenere a disposizione. L'attenzione latente MLA cambia inoltre il contenuto della cache rispetto alla tabella GQA precedente.

[Il parallelismo distribuito di vLLM](https://docs.vllm.ai/en/latest/serving/parallelism_scaling/) distingue partizione dei tensori e distribuzione degli strati per stadi. Nel primo caso contano le comunicazioni frequenti tra dispositivi. Nel secondo contano anche sbilanciamento e attesa fra stadi. Replicare il modello per servire più richieste aumenta la capacità aggregata e replica i pesi. [Mooncake](https://www.usenix.org/conference/fast25/presentation/qin) studia una separazione tra prefill e decode organizzata intorno al trasferimento e riuso del KV. Spostare 1 GiB su un collegamento effettivo da 10 GiB/s costa già almeno 100 ms senza code. Conviene solo se il lavoro evitato e il migliore utilizzo compensano movimento e coordinamento. Queste architetture spiegano le economie dei grandi servizi, senza giustificare la stessa complessità su una GPU singola.

## 6. Lavoro asincrono, prezzi e pareggio

[Background mode di OpenAI](https://developers.openai.com/api/docs/guides/background) disaccoppia attesa del client ed esecuzione. [Batch API](https://developers.openai.com/api/docs/guides/batch) documenta invece una finestra di 24 ore e una riduzione del 50% rispetto alle API sincrone per il percorso descritto. Sono condizioni commerciali da riconsultare, non proprietà dell'asincronia. Un riepilogo differibile può tollerare una coda. La risposta su uno spazio libero adesso perde valore. Anche un'attività differita deve riesaminare cancellazioni, correzioni e permessi avvenuti nel frattempo.

Per le API, sommare per ogni chiamata input ordinario, scritture e letture cache alle tariffe pertinenti, output fatturato, strumenti e servizi esterni. Le categorie devono essere disgiunte per evitare doppi conteggi. Per il locale distinguere costo già sostenuto del PC da acquisto incrementale, energia aggiuntiva rispetto al riposo, manutenzione e disponibilità. [MLCommons Power](https://docs.mlcommons.org/inference/power/) offre un riferimento metodologico per il perimetro energetico. La potenza di targa della sola GPU non misura il consumo dell'intero lavoro.

Se F è il costo fisso incrementale mensile, L il costo variabile locale per esito utile e A quello API comparabile, il pareggio puramente economico è F / (A − L) quando A > L e i costi unitari sono stabili. In un sistema ibrido L comprende anche i rinvii al cloud. Il denominatore deve comprendere solo risultati di qualità equivalente, mentre il numeratore dei costi include errori, tentativi e lavoro sprecato. Un chiarimento necessario può essere un esito utile se il compito era sciogliere un'ambiguità. Contarlo automaticamente come modifica riuscita falserebbe il confronto.

**Limite della ricerca.** Restano sconosciuti il mix reale di conversazioni, la quota di prefissi riusabili, il carico simultaneo, la qualità per lingua e la memoria effettivamente libera. I calcoli isolano le variabili che cambiano la conclusione. Non stabiliscono un vincitore tra locale, API e soluzione ibrida. Qui si conclude il riesame dei cinque temi del primo studio.
