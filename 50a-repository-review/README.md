# 50A · Quale codice esterno vale la pena usare in Dante

**Ricerca tecnica · 27 dicembre 2026** · [Indice generale](../README.md) · [48 · Modelli](../48-models-and-specialization/README.md) · [49 · Dati](../49-datasets-and-validation/README.md) · [50 · Specializzazione](../50-specialization-techniques/README.md)

## Cosa sceglierei

Il guadagno più vicino per Dante può venire da tre interventi distinti. Migliorare quali fonti arrivano al modello, rendere più affidabile la struttura della proposta e spiegare perché una pianificazione non è possibile. Per i primi due ci sono componenti riutilizzabili a pesi invariati. Per il terzo esiste già un solutore nel progetto. Addestrare un modello per tutti e tre renderebbe difficile capire perché un risultato migliora o peggiora.

**Sul fine-tuning**, la scelta del 50 rimane una buona base di confronto. Se emerge un errore linguistico ricorrente dopo aver escluso limiti di dati, proiezione e istruzioni, considererei Qwen3.5 2B testuale con LoRA BF16 su bersagli dichiarati e PEFT. Un trainer compatibile, per esempio TRL, consente di esplicitare la ricetta. Terrei i modelli invariati come confronto. Il dato sulla memoria della scheda di sviluppo non dimostra che la configurazione sia eseguibile. Soup diventa interessante quando servono pesi che non entrano in memoria. Liger o una testa a blocchi rispondono a un altro problema. Le due decisioni vanno motivate separatamente.

**Sull'apprendimento personale**, Songe è utile soprattutto per distinguere preferenze modificabili e miglioramento del comportamento. Conservare un nome, correggere una preferenza o leggere una misura richiede informazioni aggiornabili per utente. Nessuno di questi casi richiede un adattatore per persona. Una nuova versione condivisa può invece imparare a gestire meglio le negazioni o a preservare le eccezioni ricorrenti.

## Come leggere lo studio

| Capitolo | Domanda risolta |
|---|---|
| [50A.1 · Memoria GPU](01-memoria-gpu.md) | Cosa rende plausibile Soup, quando serve Unsloth e quali ottimizzazioni si escludono? |
| [50A.2 · Adattatori e lezioni](02-adattatori.md) | Quanto si risparmia davvero con meno parametri e cosa si può apprendere senza incorporare dati personali nei pesi? |
| [50A.3 · Orchestrazione](03-orchestrazione.md) | Dove collegare ricerca e grammatica, come limitare il lavoro e cosa accade se il client si disconnette? |
| [50A.4 · Valutazione](04-valutazione.md) | Come cercare alternative senza contaminare il giudizio finale né esportare le conversazioni? |
| [50A.5 · Pianificazione e ingressi](05-pianificazione.md) | Quale motore è già presente, come estenderne le spiegazioni e dove confinare voce, documenti e strumenti accessori? |
| [Registro verificabile](06-fonti.csv) | Quali file sono citati, in quale revisione e con quale identificativo Git? |

## Percorso di una richiesta attraverso i componenti

Esempio inventato. «A che punto sono con il corso d'inglese? Da venerdì sposta le lezioni serali, tranne quella già confermata. Preferisco il mattino».

1. **Comprensione.** Distinguere una lettura, una richiesta di spostamento con eccezione e una possibile preferenza. Se la proiezione dell'input perde la clausola finale, correggere la proiezione prima di scegliere un altro modello. Una grammatica può vincolare la forma di una proposta, lasciando disponibile un esito di chiarimento.
2. **Identificazione.** Recuperare i corsi ammissibili. Se manca il riferimento corretto, indagare la ricerca. Se compare ma viene superato da un corso omonimo, è pertinente un riordinatore. Se restano due corsi indistinguibili, chiedere quale prima di operare.
3. **Lettura.** Acquisire dati mirati su sedute e risultati dal dominio. Il modello può spiegarli. Un riordinatore testuale non deve stimare il numero di lezioni concluse.
4. **Proposta.** Risolvere data, fuso, vincoli e portata effettiva del cambiamento. Quando il problema è coperto da un solutore, generare e verificare una proposta con i dati attuali. Per una modifica fuori dal perimetro disponibile esplicitare il limite. Nessuna implicazione di pieno supporto alle modifiche di serie da Home.
5. **Memoria ed effetti.** Distinguere una preferenza stabile da un'indicazione per il piano corrente. L'eventuale adozione in memoria ha un ciclo di vita proprio. La cancellazione della conversazione non elimina un fatto personale già acquisito. L'esecuzione di una modifica della Timeline segue le regole del dominio e richiede un esito verificabile distinto.
6. **Miglioramento condiviso.** Se l'errore è sistematicamente perdere «tranne», costruire famiglie sintetiche con e senza eccezione. Valutare una modifica delle istruzioni prima di aggiornare i pesi. Nessun bisogno di trasformare la storia reale dell'utente in dati di addestramento.

È una mappa delle responsabilità per valutare le integrazioni. Non è il resoconto di un'esecuzione né una nuova specifica del prodotto.

## Le 14 repository riprese dalla discussione

| Repository e revisione | Licenza del riferimento | Posizione per Dante | Uso e limite principale |
|---|---|---|---|
| [MakazhanAlpamys/Soup](https://github.com/MakazhanAlpamys/Soup/tree/6f3a9ead18ecfea58e8436acfefe0df604c6c415) | [Apache 2.0](https://github.com/MakazhanAlpamys/Soup/blob/6f3a9ead18ecfea58e8436acfefe0df604c6c415/LICENSE) | [Laboratorio separato](01-memoria-gpu.md) | Streaming degli strati se il collo di bottiglia sono i pesi residenti. Ambiente Python distinto. |
| [unslothai/unsloth](https://github.com/unslothai/unsloth/tree/52cbd564bc17ffd9b1631cb2d6dc121d727addd5) | [Apache 2.0 core](https://github.com/unslothai/unsloth/blob/52cbd564bc17ffd9b1631cb2d6dc121d727addd5/LICENSE) | [Alternativa al trainer di riferimento](01-memoria-gpu.md) | Ottimizzazioni LoRA se i moduli effettivi coincidono. Studio ha licenza distinta. |
| [thousandml/training-factory](https://github.com/thousandml/training-factory/tree/6fda50650280cb7f9817c9510183544f8b94c146) | [ThousandML v2.2](https://github.com/thousandml/training-factory/blob/6fda50650280cb7f9817c9510183544f8b94c146/LICENSE.md) | [Escludere dalla base](02-adattatori.md) | Studiare il caricamento di adattatori. Dipendenza da componenti proprietari e condizioni commerciali nel tempo. |
| [experientiallabs/experiential](https://github.com/experientiallabs/experiential/tree/9f021c49c9b3c68eba74e02769191028fe8e5d70) | [Apache 2.0](https://github.com/experientiallabs/experiential/blob/9f021c49c9b3c68eba74e02769191028fe8e5d70/LICENSE) | [Principi](03-orchestrazione.md) | Configurazione per revisione, concorrenza limitata e prenotazione su più limiti. Escludere la raccolta desktop. |
| [sous-labs/songe](https://github.com/sous-labs/songe/tree/7f3937009894e87a760e4794a9f9ba447ac89717) | [Apache 2.0](https://github.com/sous-labs/songe/blob/7f3937009894e87a760e4794a9f9ba447ac89717/LICENSE) | [Principi](02-adattatori.md) | Lezioni, recupero di casi precedenti e verifica della deriva. Tenere separata la memoria personale. |
| [karpathy/autoresearch](https://github.com/karpathy/autoresearch/tree/228791fb499afffb54b46200aca536f79142f117) | [MIT dichiarata](https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/README.md#L90-L92) | [Metodo](04-valutazione.md) | Isolare la parte variabile e bloccare il valutatore. Evitare la modifica autonoma del prodotto. |
| [mlflow/mlflow](https://github.com/mlflow/mlflow/tree/0474c03ee856bb95d7bd53d061ddee2326e89eb3) | [Apache 2.0](https://github.com/mlflow/mlflow/blob/0474c03ee856bb95d7bd53d061ddee2326e89eb3/LICENSE.txt) | [Rinviare](04-valutazione.md) | Catalogo di esperimenti quando i risultati locali diventano difficili da confrontare. Solo esportazione selettiva. |
| [google/or-tools](https://github.com/google/or-tools/tree/551ad10d94835c99e5e1e684500d3db398c0e345) | [Apache 2.0](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/LICENSE) | [Già in Dante](05-pianificazione.md) | Riutilizzare CP-SAT e verificatore. Interessante spiegare i conflitti di vincoli. |
| [stablyai/orca](https://github.com/stablyai/orca/tree/65b04fbaeb27050c4988a01173d34b7bd0a581ae) | [MIT](https://github.com/stablyai/orca/blob/65b04fbaeb27050c4988a01173d34b7bd0a581ae/LICENSE) | [Fuori dal prodotto](05-pianificazione.md) | Idea di proprietà esplicita delle sessioni tra lavori concorrenti. |
| [Ray-lea/Argus](https://github.com/Ray-lea/Argus/tree/3e448e0bdbef8a31936d9800c02e3265de0d6713) | [AGPL v3](https://github.com/Ray-lea/Argus/blob/3e448e0bdbef8a31936d9800c02e3265de0d6713/LICENSE) | [Fuori dal prodotto](05-pianificazione.md) | Separare le generazioni dei contatori dopo riavvii. Evitare il monitoraggio desktop. |
| [Leonxlnx/cinetic](https://github.com/Leonxlnx/cinetic/tree/07e41b240ad41e3831732b2257e491882b6c4ef3) | [MIT](https://github.com/Leonxlnx/cinetic/blob/07e41b240ad41e3831732b2257e491882b6c4ef3/LICENSE) | [Fuori dal prodotto](05-pianificazione.md) | Eventuali dimostrazioni video. Dipendenze Remotion da valutare separatamente. |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/6232af2d96dd32274d7fbbac67c3ae3f3fffc71d) | [MIT](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/6232af2d96dd32274d7fbbac67c3ae3f3fffc71d/LICENSE) | [Strumento di sviluppo](05-pianificazione.md) | Ricerca lessicale in linee guida di interfaccia. Escludere il vocabolario generico dal dominio personale. |
| [opendatalab/MinerU](https://github.com/opendatalab/MinerU/tree/61a9969cc6090da503be4c00dd91b761ae31cad3) | [MinerU con condizioni aggiuntive](https://github.com/opendatalab/MinerU/blob/61a9969cc6090da503be4c00dd91b761ae31cad3/LICENSE.md) | [Ingresso futuro](05-pianificazione.md) | Struttura e provenienza per documenti complessi. Verificare attribuzione, qualità e licenze dei pesi. |
| [openai/whisper](https://github.com/openai/whisper/tree/86098128c0b4f24f0e2aa2994de830614b474227) | [MIT](https://github.com/openai/whisper/blob/86098128c0b4f24f0e2aa2994de830614b474227/LICENSE) | [Ingresso futuro](05-pianificazione.md) | Riferimento per la trascrizione. Separare audio, testo e autorizzazione all'azione. |

## Le 9 estensioni della ricerca

| Repository e revisione | Licenza del riferimento | Posizione per Dante | Uso e limite principale |
|---|---|---|---|
| [huggingface/sentence-transformers](https://github.com/huggingface/sentence-transformers/tree/127d1dea0ffe09097fcb08c57f71541c637e4e76) | [Apache 2.0](https://github.com/huggingface/sentence-transformers/blob/127d1dea0ffe09097fcb08c57f71541c637e4e76/LICENSE) | [Candidato diretto](03-orchestrazione.md) | Separare recupero e riordinamento. Valutare pesi esistenti prima del fine-tuning. |
| [mlc-ai/xgrammar](https://github.com/mlc-ai/xgrammar/tree/91c318aa4632cd82826aca5508f2b87ea9383887) | [Apache 2.0](https://github.com/mlc-ai/xgrammar/blob/91c318aa4632cd82826aca5508f2b87ea9383887/LICENSE) | [Candidato nel motore](03-orchestrazione.md) | Generazione vincolata se l'interfaccia espone la decodifica e manca una funzione equivalente. |
| [gepa-ai/gepa](https://github.com/gepa-ai/gepa/tree/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47) | [MIT](https://github.com/gepa-ai/gepa/blob/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47/LICENSE) | [Alternativa ai pesi](04-valutazione.md) | Ottimizzare esempi e istruzioni con un insieme separato di validazione e limiti di costo. |
| [huggingface/peft](https://github.com/huggingface/peft/tree/ffbece50fa9bb146853a28e92e5cc4cb9f4a31af) | [Apache 2.0](https://github.com/huggingface/peft/blob/ffbece50fa9bb146853a28e92e5cc4cb9f4a31af/LICENSE) | [Riferimento per adattatori](02-adattatori.md) | LoRA iniziale. LoRA-FA o VeRA soltanto se conviene ridurre gli aggiornamenti o per un vantaggio sul compito. |
| [huggingface/trl](https://github.com/huggingface/trl/tree/651791eb03249025d946a7a951d9fdc3ece28ec7) | [Apache 2.0](https://github.com/huggingface/trl/blob/651791eb03249025d946a7a951d9fdc3ece28ec7/LICENSE) | [Riferimento per il trainer](01-memoria-gpu.md) | Scegliere una versione coerente con il resto della catena. Distinguere le implementazioni della perdita. |
| [linkedin/Liger-Kernel](https://github.com/linkedin/Liger-Kernel/tree/b8acbbef029e0ee1de00a2b04c4c858d924387cf) | [BSD 2-Clause](https://github.com/linkedin/Liger-Kernel/blob/b8acbbef029e0ee1de00a2b04c4c858d924387cf/LICENSE) | [Ottimizzazione condizionata](01-memoria-gpu.md) | Operazioni fuse quando il problema sono i tensori temporanei. Escludere sovrapposizioni sullo stesso forward. |
| [apple-aiml-research/ml-cross-entropy](https://github.com/apple-aiml-research/ml-cross-entropy/tree/3de376c106a1916bc5e1b619f9c77c87a461ee1c) | [Apple](https://github.com/apple-aiml-research/ml-cross-entropy/blob/3de376c106a1916bc5e1b619f9c77c87a461ee1c/LICENSE) | [Alternativa a Liger](01-memoria-gpu.md) | Proiezione e perdita senza materializzare l'intero tensore. Controllare precisione e filtraggio. |
| [BerriAI/litellm](https://github.com/BerriAI/litellm/tree/af0e5fda2e66a4ff370a6217646ecf7d3aa39e63) | [MIT con eccezione enterprise](https://github.com/BerriAI/litellm/blob/af0e5fda2e66a4ff370a6217646ecf7d3aa39e63/LICENSE) | [Principi e adattatore eventuale](03-orchestrazione.md) | Gestione degli annullamenti. Evitare un secondo sistema indipendente di rotte, ritentativi e costi. |
| [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper/tree/619594221564e7928c830db85773aa407a047dcc) | [MIT](https://github.com/SYSTRAN/faster-whisper/blob/619594221564e7928c830db85773aa407a047dcc/LICENSE) | [Alternativa a Whisper](05-pianificazione.md) | Confrontare CPU INT8 e GPU a parità di filtri se la dettatura diventa utile. |

## Scelte che possono convivere e scelte alternative

| Combinazione | Decisione tecnica |
|---|---|
| Riordinatore, grammatica e solutore | Compatibili in fasi diverse. Ogni fase richiede la propria verifica e può rimanere assente se inutile. |
| GEPA e LoRA | Confrontare prima a modello invariato. Se si modifica anche l'adattatore, ripetere il confronto con le istruzioni originali per isolare l'effetto. |
| PEFT, TRL e Unsloth | Possono avere ruoli complementari. Verificare versioni, moduli sostituiti e titolarità del ciclo di training. Tenerne una configurazione semplice di riferimento. |
| Soup e backend Dante | Ambienti Python incompatibili nelle revisioni lette. Scambio di artefatti versionati, senza importare il trainer nel servizio applicativo. |
| TRL con proiezione a blocchi, Liger e Cut Cross-Entropy | Se sostituiscono la medesima proiezione finale sceglierne una. Altri kernel possono avere perimetri distinti. |
| Experiential, LiteLLM e Dante | Utili come riferimenti. Una sola autorità decide il singolo invio e ne riconcilia la spesa. |
| Whisper e faster-whisper | Implementazioni alternative della trascrizione. Evitare di concatenarle senza un problema specifico da risolvere. |

## Evidenza e limiti

Sono stati analizzati percorsi mirati del sorgente, manifesti, licenze e documentazione degli autori. Ogni collegamento al codice è fissato a una revisione. Il registro CSV deduplica i file citati per repository, revisione e percorso. Per OR-Tools è usato il tag v9.15 coerente con la serie adottata da Dante. Per TRL sono distinte una revisione di sviluppo e la v0.29.0. Il conteggio considera un solo progetto anche se ne sono citate più versioni.

Il riferimento applicativo è [Dante su codex/phase-2-ai alla revisione 414248705d](https://github.com/MattiaRubino/dante/tree/414248705d277281d1f3b2043d425eb874503659). Al ricontrollo sulla [revisione 778f60ce1c](https://github.com/MattiaRubino/dante/tree/778f60ce1c5af32e480038f706dfb3e3d27687e4) i 20 file applicativi e di specifica citati conservavano gli stessi identificativi di contenuto Git. La verifica riguarda quei file e quelle revisioni.

Le licenze indicano il testo trovato nel riferimento collegato. Dipendenze, pesi, dataset, redistribuzione e condizioni applicabili al caso commerciale richiedono un controllo sulla versione effettivamente scelta. Nessuna verifica esaustiva delle catene di dipendenza. I dati dei produttori sono attribuiti, i numeri dimensionali sono calcoli e gli esempi di comportamento sono ipotesi. Nessuna installazione di questi componenti, modifica dell'applicazione, prova dei modelli, acquisizione di dati personali o chiamata a pagamento. Le decisioni qui espresse sono raccomandazioni di ricerca.
