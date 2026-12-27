# 50.6 · Componenti riusabili, compatibilità e ritorno alla versione precedente

[Indice](README.md) · [Decisioni sul training](04-addestramento.md)

## 1. Quale codice prendere in considerazione

Questa è una scelta di candidati per il laboratorio. La presenza di un progetto pubblico non dimostra che un checkpoint, una precisione e un motore funzionino insieme. Non è stato aggiunto alcun pacchetto al repository applicativo.

| Componente | Pezzo utile | Come lo userei | Dipendenza o criterio di esclusione |
|---|---|---|---|
| [Sentence Transformers](https://github.com/huggingface/sentence-transformers) | Codifica, confronti, campionamento, perdite per encoder e cross-encoder | Prima scelta per studiare B sul materiale ammesso con ID sintetici | Verificare pooling, prompt, modello di punteggio e assenza di falsi negativi. Il riordinatore generativo Qwen richiede il suo protocollo |
| [Transformers](https://github.com/huggingface/transformers) | Checkpoint, tokenizer, template e rappresentazione di riferimento | Riferimento per confrontare base, moduli adattati ed esportazioni | Fissare release e revisione. Verificare famiglia ibrida, sottocomponenti testuali e compatibilità di eventuali estensioni |
| [PEFT](https://github.com/huggingface/peft) | Configurazione dei target, LoRA, salvataggio e caricamento degli adattatori | Una sola autorità per la configurazione dell'adattatore nel primo percorso | Verificare moduli inclusi, chiavi salvate e compatibilità con fusione e motore di destinazione |
| [TRL](https://github.com/huggingface/trl) | [SFTTrainer](https://huggingface.co/docs/trl/sft_trainer), gestione degli esempi e metodi di preferenza opzionali | Prima via di riferimento per supervisionato con PEFT | Ispezionare maschere, template, token persi, normalizzazione e differenze fra versioni. GKD e GRPO rinviati |
| [Unsloth](https://github.com/unslothai/unsloth) | Ottimizzazioni di memoria e kernel per una GPU, percorsi di esportazione | Alternativa per rendere fattibile il 2B se il riferimento consuma troppo | Confrontare con input identico. Un cambio di template, precisione o blocchi aggiornati rende il confronto di sistema |
| [LLaMA-Factory](https://github.com/hiyouga/LlamaFactory) e [Axolotl](https://github.com/axolotl-ai-cloud/axolotl) | Ricette dichiarative per campagne con più basi | Valutarne uno se la gestione delle configurazioni diventa il costo dominante | Evitare più livelli di configurazione attorno allo stesso trainer. Verificare il supporto effettivo della combinazione scelta |
| [SetFit](https://github.com/huggingface/setfit) e [GLiNER](https://huggingface.co/fastino/gliner2.5-multi-v1) | Classificazione, riconoscimento e legami | Solo per sottocompiti di A dove la forma richiesta è preservabile | Non sostituiscono le verifiche di C07–C09 o il proprietario K44 |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | Inferenza locale GGUF, grammatiche e possibilità di adattatori | Verificare il formato leggero sul PC e il percorso di esportazione | Supporto concreto di architettura, target, conversione, token di controllo e grammatica |
| [vLLM](https://docs.vllm.ai/en/latest/features/lora/) | Servizio GPU, gestione di richieste concorrenti e adattatori compatibili | Candidato per lo studio del server nel 53 | Misurare convivenza di adattatori, memoria di contesto e capacità a carico misto |
| [RouteLLM](https://github.com/lm-sys/RouteLLM) | Confronto di selettori su preferenze | Riferimento di ricerca per una fase con esiti appaiati | Non portare pesi e soglie generici nel gateway di Home |

**Composizione iniziale minima.** Per B basta un lettore sperimentale delle sole storie sintetiche, il confronto lessicale e un encoder congelato. Per A basta prima valutare la vista esistente e la base congelata. Transformers, PEFT e TRL diventano pertinenti se serve adattamento. Unsloth va considerato per il percorso locale senza rendere la disponibilità di una sua ottimizzazione un requisito di prodotto.

## 2. Un modello per compito, una base comune o più adattatori

| Composizione | Cosa si condivide | Vantaggio | Costo e condizione per scartarla |
|---|---|---|---|
| Generatore congelato per più profili | Pesi e motore | Manutenzione minima, nessun training | Se i difetti si concentrano in un solo profilo, evitare di cambiare l'intero modello senza confronto |
| Encoder indipendente e generatore | Perimetro e regole applicative, modelli distinti | Ognuno può essere aggiornato rispetto al proprio obiettivo | Due artefatti da qualificare. Rimuovere l'encoder se il lessicale raggiunge già il risultato utile |
| Un adattatore comune ai tre profili | Base, tokenizer, grammatica per ciascun compito, aggiornamento condiviso | Possibile trasferimento fra ancoraggi e vincoli simili | Misurare interferenza, prevalenza della classe frequente, regressioni nelle altre lingue e raggio del ritorno di versione |
| Una base con adattatori separati per capacità | Pesi principali e parte dell'infrastruttura | Aggiornamento selettivo dei compiti e minore duplicazione dei pesi | Supporto specifico dei target e rischio di ridurre il batching. Le diverse configurazioni restano da qualificare |
| Specialisti indipendenti | Solo interfacce logiche e controlli | Formati e dimensioni adeguati a ciascun compito, per esempio classificatore CPU e generatore GPU | Maggiori costi fissi e di distribuzione. Evitare la cascata se la maggior parte degli ingressi raggiunge comunque il generatore |

**Come decidere fra adattatore unico e più adattatori.** Aprire il confronto solo se due o più capacità dimostrano un difetto linguistico residuo distinto. Preparare una matrice in cui ciascuna riga è una configurazione e ogni colonna un profilo per lingua. Includere la base, i singoli adattatori e il candidato comune. A parità di radici e token disponibili per compito confrontare guadagni diagonali e perdite sugli altri profili. Riportare anche il costo totale di training, perché più addestramenti indipendenti possono ricevere più calcolo. Se il candidato comune migliora la media ma perde il controllo delle sole anteprime in italiano, la media non lo qualifica.

Per un servizio con mille utenti, i pesi di una configurazione possono essere condivisi fra richieste compatibili e replicati per capacità. Le istanze, le cache, i contesti e le autorizzazioni hanno cicli diversi. Una replica per utente non è una necessità di progetto. Non assegnare un adattatore personale per immagazzinare preferenze. Un piano commerciale può limitare modelli e budget ammissibili. I controlli di sottrazione dati, autorizzazione, revoca ed esecuzione restano gli stessi.

## 3. Dal checkpoint all'artefatto che verrà realmente servito

Il [formato PEFT](https://huggingface.co/docs/peft/developer_guides/checkpoint) conserva di norma i parametri dell'adattatore e la configurazione. Il piccolo file non è un modello autonomo. La riproduzione richiede la base esatta e tutti gli altri elementi della composizione.

| Passaggio futuro | Verifica di equivalenza | Perdita localizzata |
|---|---|---|
| T0 · Base originale | Testo reso dal template, token di controllo, input e output di riferimento | Difetto della base, del template o del contratto |
| T1 · Base più adattatore in memoria | Confronto su stessi casi e con adattatore disabilitato | Vantaggio effettivo o interferenza |
| T2 · Processo pulito, adattatore ricaricato | Base, tokenizer, nomi target, pesi aggiuntivi, precisione, esiti | Dipendenza nascosta dallo stato del training |
| T3 · Eventuale copia fusa ad alta precisione | Stessa semantica, tolleranze numeriche dichiarate, stessi vincoli | Effetti della fusione, valori mancanti o precisione diversa |
| T4 · Conversione senza nuova riduzione di precisione, se disponibile | Stessi template, terminazione, maschere, profili e decisioni | Difetto del convertitore o differenza di motore |
| T5 · Quantizzazione di esercizio | Errori per campo, lingua e caso difficile, rifiuti, costo e memoria | Danno introdotto dalla quantizzazione |
| T6 · Servizio effettivo | Concorrenza, richieste cancellate, cache, versioni, tempi, esiti e ricevute | Problemi che il replay individuale non fa emergere |

Se si distribuisce un adattatore separato saltare T3 e confrontare direttamente la coppia base–adattatore caricata dal motore. Se si fondono pesi usare una copia e preservare la base originale. La procedura `merge_and_unload` elimina dal modello risultante le funzionalità specifiche dell'adattatore. Non basare il recupero sul tentativo di sottrarre in seguito matrici da pesi già quantizzati.

Con QLoRA la base vista dallo studente è un'approssimazione della base originale. Fondere sulla versione originale a precisione superiore e poi quantizzare può produrre una funzione diversa dal percorso usato nel training. Anche a parità di «4 bit», NF4 in addestramento e un tipo GGUF a quattro bit non sono la stessa rappresentazione. Confrontare le composizioni realmente candidabili, mantenendo le differenze esplicite.

Per llama.cpp verificare il [convertitore dell'adattatore](https://github.com/ggml-org/llama.cpp/blob/master/convert_lora_to_gguf.py) e il [percorso di esportazione](https://github.com/ggml-org/llama.cpp/blob/master/tools/export-lora/README.md) sul tipo esatto di matrice. Se il runtime omette un target, la candidatura diretta è incompleta. Valutare copia fusa, altro motore o rinuncia. Per vLLM verificare fra le altre cose [numero di adattatori simultanei e rango](https://docs.vllm.ai/en/stable/api/vllm/config/lora/). Il fatto che una base sia servibile non dimostra che un adattatore sui blocchi di attenzione lineare lo sia.

## 4. Identità e isolamento

Estendere concettualmente la composizione già qualificata da [C18-02 e C18-09](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/ai/43-low-level-design/18-gateway.md) con i dati seguenti quando applicabili. Prima dell'implementazione riconciliare il manifesto con i campi già disponibili. Evitare un secondo catalogo indipendente.

| Sezione | Evidenza minima |
|---|---|
| Base | Repository, revisione immutabile, impronte dei file, licenza, configurazione, tokenizer e token speciali |
| Adattamento | Impronta della base, moduli e forme, rango, scala, bias, precisione, eventuali teste aggiuntive, modalità di fusione e artefatto finale |
| Dati | Versione e impronta del manifesto, radici per partizione, sorgenti e diritti, trasformazioni, docente, quarantene e dipendenze |
| Apprendimento | Versioni librerie e kernel, ambiente, semi, micro-lotto, accumulo, token effettivi, ottimizzatore, calendario del tasso, arresto e criterio di selezione |
| Inferenza | Motore, revisione, quantizzazione, template, istruzione, lingua, schema, arresto, limiti, eventuale chiave dello spazio vettoriale |
| Qualificazione | Profilo, perimetro di dati, destinatario, prove per lingua e rischio, regressioni, spesa e tempi, condizioni di arresto e ritorno |
| Esercizio | Versione selezionata dal server, stato di ammissione, gestione delle richieste già partite e configurazione precedente ancora ammissibile |

La richiesta dell'utente non può indicare percorsi di file, repository o adattatori da caricare. Usare configurazioni ammesse dal servizio, con disponibilità verificata prima dell'inoltro. Trattare un cambio di adattatore come una variazione della funzione del modello. Separare le cache dei prefissi per composizione e perimetro ammesso. La coincidenza dei token non autorizza riuso fra account. Conservare tracce di decisione minimizzate, senza archiviare chat o testi privati come materiale di apprendimento.

## 5. Ritiro e risposte perse

**Aggiornamento applicativo verificato durante lo studio.** Dopo la base di lettura del 50 sono arrivati [due ulteriori commit](https://github.com/MattiaRubino/dante/compare/beb0127d585d2638877755d006047d4318cf5f2a...742c468aa89fcdd0b56c32e9d83a0e850436ed80). La [revisione di K07](https://github.com/MattiaRubino/dante/blob/742c468aa89fcdd0b56c32e9d83a0e850436ed80/docs/architecture/personal-knowledge/46-personal-knowledge-lld/01-contratti.md) e il [Profilo](https://github.com/MattiaRubino/dante/blob/742c468aa89fcdd0b56c32e9d83a0e850436ed80/docs/frontend/app-shell/memory.md) precisano il recupero dell'esito. Una risposta persa a una modifica porta a consultare in lettura la ricevuta della medesima richiesta, con verifica della sessione. Per l'autorizzazione salute contano la decisione ancora corrente e i vincoli specifici. Una ricevuta assente o incompatibile non dimostra che la modifica sia stata annullata.

Questa modifica riguarda il Profilo. Non se ne deduce che ogni azione della chat abbia già quelle API. Il principio trasferibile è separare il tentativo di inferenza dall'effetto di dominio. Se il modello diventa indisponibile dopo l'effetto, nessuna nuova configurazione deve rieseguire la modifica per ricostruire una risposta. Chiedere lo stato all'autorità pertinente e comunicare soltanto l'esito verificato. L'eventuale costo del primo tentativo non scompare.

Se una revisione del modello regredisce, bloccare nuove selezioni di quella composizione, riesaminare quelle in corso e considerare soltanto una configurazione precedente ancora autorizzata. Se la causa è un ritiro di materiale di addestramento, ricostruire l'albero delle dipendenze fino a dati, adattatori, copie fuse, conversioni e risultati. Isolare i derivati coinvolti e rivalutare da una base pulita. Eliminare un file di esempi non dimostra che sia sparito l'effetto già appreso. Questa è anche la ragione pratica per tenere fuori dai pesi la memoria individuale.

## 6. Passaggio agli studi successivi

- **53, infrastruttura.** Distinguere macchina di sviluppo, eventuale macchina temporanea di training e servizio continuativo. Dimensionare per token, code, picchi, contesti, composizioni residenti e recupero dopo errori. Confrontare anche il costo di non mantenere un generatore locale.
- **51, sperimentazione.** Trasformare soltanto i bivi sopravvissuti in confronti preregistrati. Tenere separati i percorsi a pesi invariati e ogni eventuale lavoro che apprende parametri. Il 49 resta il riferimento su radici, lingue e riserva.
- **52, integrazione.** Considerare solo candidati con prove favorevoli e margini dichiarati. Riconciliare la configurazione con le porte applicative effettive, il perimetro dati, le prove di recupero e il ritorno di versione. Nessun collegamento automatico a Home discende da questo documento.
