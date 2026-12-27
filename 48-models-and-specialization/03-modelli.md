# 48.3 · Modelli, formati e decisioni di selezione

[Indice](README.md) · [Inventario e hash di Dante](https://github.com/MattiaRubino/dante/blob/f24246f78494e2aac9a1db2f6252f1d6a615bfe8/apps/backend/config/intelligence/lab/weights.json) · [Misure storiche](https://github.com/MattiaRubino/dante/blob/d4ccaf6051fa393036eed984ce6afce52e7f68d5/docs/architecture/dante-ai-implementation-baseline-final.md)

## 1. Il punto di partenza è un laboratorio già popolato

I 17 artefatti nel manifesto comprendono tredici modelli di dialogo, due encoder, un riordinatore e uno specialista di chiamata. Le prove provengono dal portatile di sviluppo. Le prime due colonne numeriche sono misure di inferenza del giro diretto a 16K del 19 dicembre 2026 su RTX 5070 Laptop da 8.151 MiB in WSL. La velocità è quella del motore su due richieste brevi a caldo e la memoria è il massimo campionato dell'intera GPU. Le altre colonne provengono dal giro bilingue più difficile, con quattro gruppi fino a 12 casi ciascuno. I pesi di dialogo sono Q4_K_M eccetto GPT-OSS in MXFP4.

| Modello | Token/s | MiB | Invii su 48 | Esiti utili | Conformi | Decisione di ricerca |
|---|---:|---:|---:|---:|---:|---|
| LFM3 1.7B | 200,0 | 1.472 | 39 | 4 | 4 | Confronto di velocità, nove turni saltati |
| Qwen3.5 2B | 179,1 | 1.642 | 48 | 7 | 6 | Candidato economico per estrazione stretta |
| Gemma 4 E2B | 137,6 | 1.796 | 48 | 14 | 12 | Principale alternativa leggera |
| Ministral 3 3B Instruct | 125,4 | 3.946 | 48 | 11 | 9 | Riserva se serve una famiglia diversa |
| SmolLM3 3B | 123,5 | 3.220 | 48 | 1 | 0 | Fermare il confronto generale con questo profilo |
| Qwen3.5 4B | 95,4 | 3.408 | 48 | 15 | 14 | Primo riferimento locale di qualità per il linguaggio strutturato |
| Gemma 4 E4B | 83,8 | 3.496 | 48 | 17 | 11 | Confronto se pesa la qualità semantica o il formato è recuperabile |
| Qwen3.5 9B | 59,5 | 5.698 | 48 | 13 | 11 | Seconda linea, latenza storica parzialmente confusa da altro carico |
| Ministral 3 8B Instruct | 33,9 | 6.004 | 48 | 10 | 4 | Rinviare |
| Ministral 3 8B Reasoning | 32,9 | 6.004 | 48 | 7 | 5 | Rinviare, riconsiderare con budget di ragionamento adeguato |
| GPT-OSS 20B | 33,4 | 6.100 | 30 | 10 | 8 | Carico misto CPU/GPU, 18 turni saltati |
| Qwen3 8B | 20,6 | 6.020 | 48 | 10 | 8 | Rinviare sul portatile |
| Gemma 4 12B | 14,5 | 6.080 | 48 | 21 | 16 | Controllo superiore locale, esecuzione mista |

Somma di controllo del registro, 597 invii su 624 pianificati. Un esito utile ammette varianti che possono violare un vincolo formale. La conformità tiene conto anche dei giudizi sui turni aperti. Questi conteggi non sono misure di esattezza sui tre profili P2. I sei invii diretti per modello del primo ciclo e il breve dialogo a tre turni del secondo protocollo hardware verificavano altro. Un modello capace di generare testo e superare tre turni elementari può ancora fallire sul compito reale.

**Perché tenere Gemma E2B.** Nello stesso giro ha ottenuto 12 esiti conformi contro 6 del Qwen 2B con 154 MiB di differenza nel massimo campionato del distinto giro hardware. È un motivo per includerlo nella comparazione, senza estrapolare un raddoppio di qualità. Qwen 4B permette di verificare quanto guadagna la stessa famiglia salendo di taglia. Se E2B e 4B risolvono già il compito senza adattamento, addestrare 2B ha senso solo con un vantaggio economico o operativo misurabile.

## 2. Gli altri quattro artefatti

| Candidato | Primo posto IT / EN nel giro difficile | MRR IT / EN | Impiego |
|---|---|---|---|
| Base lessicale | 44,17% / 45,21% | 0,612 / 0,624 | Controllo obbligatorio per termini espliciti |
| [BGE-M3](https://huggingface.co/BAAI/bge-m3) F16 | 62,5% / 87,5% | 0,813 / 0,938 | Prima estensione semantica per la traccia già disponibile |
| [Qwen3 Embedding 0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) Q8_0 | 62,5% / 87,5% | 0,813 / 0,938 | Alternativa diretta a BGE, con istruzioni proprie |
| [Qwen3 Reranker 0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) Q8_0 | 75% / 75% | 0,875 / 0,854 | Solo se l'insieme già recuperato perde prove nell'ordine |

Otto domande su dodici documenti per lingua, parità con credito frazionario. MRR è la media del reciproco della posizione del risultato atteso. In un giro più semplice di sei domande per lingua BGE aveva raggiunto il primo posto in tutti i casi. Nel giro difficile nessuno dei tre specialisti mette al primo posto la visita valida in presenza di alternative simili in entrambe le lingue. Lo stato va risolto dal dominio. Il riordinatore vedeva tutti i documenti, una condizione più favorevole rispetto a una selezione SQL incompleta. Punteggi uguali di due encoder non implicano stessi errori. Prima di combinarli servono i disaccordi per caso.

Il quarto specialista è [FunctionGemma 270M](https://huggingface.co/google/functiongemma-270m-it) Q8_0. Nel protocollo iniziale ripeteva la chiamata fino al limite. Arrestando la generazione su `<end_function_call>` il controllo di forma e contenuto passa in tre casi su tre. Sul successivo compito meteo produce 2/4 chiamate corrette in italiano e 3/4 in inglese. La correzione della città fallisce in entrambe le lingue. Correggere il protocollo rimuove un difetto tecnico. Il cambio di bersaglio resta una prova semantica autonoma. Nessuna chiamata è stata eseguita.

## 3. Alternative che aggiungono un'informazione nuova

### Estrattori e classificatori

| Candidato | Cosa produce | Perché merita spazio o quando escluderlo |
|---|---|---|
| [GLiNER2.5 Multi v1](https://huggingface.co/fastino/gliner2.5-multi-v1) · 287M · Apache-2.0 | Entità, etichette, record, attributi e relazioni su base mDeBERTa. Uso locale anche CPU. | Primo confronto per soggetto, durata e riferimenti. Nessun risultato specifico trovato sulla semantica italiana di Dante. Una relazione indovinata non sostituisce un ancoraggio testuale. |
| [SauerkrautLM-GLiNER](https://huggingface.co/VAGOsolutions/SauerkrautLM-GLiNER) · MIT | Entità con etichette proposte, addestramento dichiarato anche in italiano e inglese. | Confronto linguistico mirato se GLiNER2.5 perde entità in italiano. Verificare separatamente estrazione e legami. |
| [SetFit](https://github.com/huggingface/setfit) con encoder multilingue | Etichette da pochi esempi annotati per classe. | Utile per confronto tra regole e classificazione di atti. Incapace da solo di fornire tutte le posizioni e relazioni di C09-02. |
| [mDeBERTa-v3-base](https://huggingface.co/microsoft/mdeberta-v3-base) · MIT e [EuroBERT 210M](https://huggingface.co/EuroBERT/EuroBERT-210m) · Apache-2.0 | Rappresentazioni addestrabili per etichette o coppie di frasi. | Riserva per una testa di classificazione dedicata dopo analisi di errori sistematici. Non producono da soli il grafo del turno. |
| [ModernBERT-base](https://huggingface.co/answerdotai/ModernBERT-base) e [fastText](https://github.com/facebookresearch/fastText) | Encoder da specializzare e classificatore lessicale leggero. | Priorità inferiore per la copertura bilingue del primo e la perdita di composizione del secondo. Un semplice classificatore su n-grammi può già fornire il controllo economico. |

**Errore da evitare.** L'estrattore che trova «palestra», «45 minuti» e «sabato» non è ancora un interprete di «prima facevo palestra 45 minuti, tranne il sabato, ora non più». Misurare il recupero dei frammenti, l'assegnazione al soggetto e la portata temporale separatamente. Se GLiNER deve poi passare quasi sempre al generatore, confrontare con il generatore da solo. Si conserva l'estrattore solo per un vantaggio marginale netto.

### Alternative CPU per il recupero

[Multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small) e [paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) forniscono vettori da 384 componenti. Valutare E5 per primo se la disponibilità GPU è il vincolo. Usare i prefissi previsti per domanda e passaggio anche in italiano. Verificare troncamento e lunghezza utile del singolo record. MiniLM è una riserva per parafrasi corte.

A 100.000 vettori, il solo contenuto float32 richiede circa 146,5 MiB a 384 dimensioni e 390,6 MiB a 1.024. Stima aritmetica, senza indice, colonne, repliche o overhead. I due encoder storici hanno restituito entrambi 1.024 componenti nella prova diretta. Non si può interrogare l'indice dell'uno con la rappresentazione dell'altro. Anche una variazione di pooling o prefisso può richiedere reindicizzazione.

### Generatori di riserva

- [Qwen3.5 0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) serve per esplorare il limite inferiore, se il 2B è già affidabile e il costo giustifica scendere ulteriormente.
- [Granite 4.0 1B](https://huggingface.co/ibm-granite/granite-4.0-1b), [Llama 3.2 1B](https://huggingface.co/meta-llama/Llama-3.2-1B) e [Phi-4-mini-instruct](https://huggingface.co/microsoft/Phi-4-mini-instruct) sono alternative se le famiglie principali condividono un errore, una limitazione del runtime o un vincolo di distribuzione. Distinguere base e variante istruita. Per Llama selezionare la versione istruita nel confronto di chat.
- [Qwen3.5-4B-EU-Tool](https://huggingface.co/birgermoell/Qwen3.5-4B-EU-Tool) è un confronto per isolare il beneficio di un adattamento esistente. Conservare il suo template e misurare anche le astensioni. Nessun ingresso in produzione in base alla sola scheda.

## 4. Formati, licenze e hardware

Le licenze qui sotto sono quelle dichiarate sulle schede dei checkpoint di riferimento. Prima di distribuire serve verificare anche la revisione precisa, la conversione GGUF, tokenizer, codice, dataset e obblighi della singola distribuzione. Il manifesto include conversioni di terzi, fra cui quelle dei modelli BGE e Qwen Reranker.

| Famiglia e schede | Indicazione rilevata |
|---|---|
| [Qwen 2B](https://huggingface.co/Qwen/Qwen3.5-2B), [4B](https://huggingface.co/Qwen/Qwen3.5-4B), [9B](https://huggingface.co/Qwen/Qwen3.5-9B), [Qwen3 8B](https://huggingface.co/Qwen/Qwen3-8B), Qwen3 Embedding e Reranker | Apache-2.0 |
| Gemma 4 [E2B](https://huggingface.co/google/gemma-4-E2B-it), [E4B](https://huggingface.co/google/gemma-4-E4B-it) e [12B](https://huggingface.co/google/gemma-4-12B-it) | Apache-2.0. FunctionGemma 270M riporta termini Gemma distinti |
| [Ministral 3 3B Instruct](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512), [SmolLM3](https://huggingface.co/HuggingFaceTB/SmolLM3-3B), [GPT-OSS](https://huggingface.co/openai/gpt-oss-20b), Granite 4.0 1B e MiniLM citato | Apache-2.0. Anche [Ministral 8B Instruct](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512) e [Reasoning](https://huggingface.co/mistralai/Ministral-3-8B-Reasoning-2512) riportano Apache-2.0 |
| BGE-M3, E5-small e Phi citati | MIT |
| [LFM3 1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B), Llama 3.2 | LFM Open License v1.0 e Llama 3.2 Community License. Esaminare i termini specifici prima di scegliere |

La [guida Unsloth](https://unsloth.ai/docs/models/qwen3.5/fine-tune) stima per LoRA BF16 su Qwen3.5 circa 3 GB sullo 0.8B, 5 GB sul 2B e 10 GB sul 4B. Sconsiglia QLoRA a 4 bit per questa famiglia per le differenze introdotte dalla quantizzazione. Sono stime del fornitore. Lunghezza, batch, ottimizzatore, checkpointing e altri processi cambiano il picco. I GGUF del laboratorio servono al confronto di inferenza. Per l'addestramento verificare la base originale, poi l'adattatore e infine la variante convertita effettivamente servita.

**Scelta condizionata.** Se servirà una prima LoRA sul portatile da 8 GB, partire dal 2B per fattibilità. Se un 4B intatto fornisce già un rapporto migliore tra costo e qualità, mantenerlo intatto. Misurare indipendentemente capacità sul server futuro. La RAM e la VRAM del portatile descrivono soltanto lo sviluppo.
