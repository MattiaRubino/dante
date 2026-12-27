# 50.5 · Distillazione, preferenze e scelta del modello

[Indice](README.md) · [Componenti e reversibilità](06-componenti.md)

## 1. Cosa hanno ottenuto altre aziende

I risultati sono quelli dichiarati dalle organizzazioni per un proprio problema. I sistemi di misura sono diversi. Una riduzione di token, un voto di un giudice e una riduzione di latenza non sono intercambiabili.

| Fonte primaria | Risultato o metodo dichiarato | Trasferimento ragionevole a Dante | Cosa non dedurre |
|---|---|---|---|
| [Notion, specializzazione](https://www.notion.com/blog/speed-structure-and-smarts-the-notion-ai-way) | Per la compilazione automatica di campi ad alto volume Notion riferisce latenza dimezzata con modelli specializzati | Isolare una trasformazione ripetitiva con campi e criteri verificabili | Che tutte le richieste della chat beneficino dello stesso modello o che sia noto il checkpoint esatto |
| [Notion, Auto](https://www.notion.com/blog/inside-notions-upgraded-model-router-auto) | Ambiente isolato Gymmy per riprodurre gli incarichi, confronti a coppie e calibrazione di giudizi individuali | Confrontare modelli a parità di stato, viste ammesse, capacità e strumenti | Che un giudice di qualità possa assegnare permessi o il metodo di routing interno sia interamente pubblico |
| [Indeed e OpenAI](https://openai.com/index/indeed/) | Un GPT più piccolo adattato per spiegare corrispondenze fra offerte e candidati ha richiesto il 60% di token in meno a prestazioni riferite come simili | Misurare se esempi ripetitivi nel prompt sono trasferibili a una resa breve e verificabile | Che si risparmi il 60% del costo totale o che il tuning gestito faccia parte della scelta Dante |
| [Shopify Sidekick](https://shopify.engineering/open-model-task-experts) | Sul compito GraphQL, Nemotron 3.5 Lightning passa da 37,7 a 74,5 sulla loro scala dopo sei cicli e 61.000 esempi corretti. Il riferimento era 73 | Prima affinare strumenti e protocollo, poi selezionare errori, correggerli, verificare e rivalutare lo specialista nell'applicazione | Che servano 61.000 chat o che 74,5 rappresenti la percentuale di successo su Dante |
| [LinkedIn, ricerca di lavoro](https://www.linkedin.com/blog/engineering/infrastructure/the-training-infrastructure-behind-ai-powered-job-search-eight-x-faster-multi-teacher-distillation) | Segnali separati di rilevanza, azioni degli utenti e rappresentazioni confluiscono in uno studente compatto per ranking a bassa latenza | Separare supervisione di rilevanza e verifica di stato, considerare trasferimento di punteggi se il riordinatore costa troppo | Che il numero di click sia il bersaglio giusto per un assistente personale o che serva l'infrastruttura distribuita di LinkedIn |
| [Google FunctionGemma](https://deepmind.google/models/gemma/functiongemma/) | Specializzazione di un modello molto piccolo su un catalogo delimitato di azioni | Verificare che un compito si esprima interamente nei parametri di una proposta | Che il risultato su Mobile Actions trasferisca la comprensione della memoria o garantisca autorizzazioni |

**Come li combinerei.** Da Notion prenderei il confronto su stato ripristinabile. Da Shopify la correzione selettiva dopo aver eliminato difetti di strumenti e prompt. Da Google un contratto circoscritto. Da LinkedIn la separazione fra costo di produzione delle etichette e costo del componente servito. Da Indeed il confronto fra esempi ripetuti in ogni richiesta e specializzazione. Per Dante il criterio di correttezza degli effetti rimane nel dominio e il materiale eventuale nasce da storie create appositamente.

## 2. Quando è davvero distillazione

Se il dominio sa ricostruire l'unica risposta corretta a partire da uno stato sintetico, usarla direttamente è supervisione da regola. Se un modello formula varianti linguistiche e il dominio calcola il bersaglio, si tratta di ampliamento del materiale. Si parla di distillazione quando il comportamento o la distribuzione di un docente vengono trasferiti allo studente.

| Tecnica | Serve dal docente | Compatibilità e costi | Uso candidato |
|---|---|---|---|
| Risposte complete verificate | Output finale, poi controllo indipendente | Modelli con tokenizer diversi possibili. Il docente può girare in un momento separato | Prima opzione se produrre esempi risolti a mano è il limite reale |
| Distribuzioni sui token | Punteggi sui diversi token a parità di prefisso | Richiede allineamento degli spazi e delle sequenze, molta memoria o ricalcolo. Un elenco parziale di token non equivale alla distribuzione intera | Rinviare sui generatori nel primo laboratorio |
| Probabilità di classe o margini | Punteggi per etichette comuni o differenze fra candidati | Può attraversare architetture diverse se la semantica delle classi coincide | Classificatore e riordinatore compatto |
| Rappresentazioni interne | Accesso agli stati o vettori e mappa fra dimensioni | Occorre definire quali strati, quali posizioni e quale normalizzazione allineare | Encoder più piccolo se il costo di indicizzazione è dominante |
| [Distillazione sulle risposte dello studente](https://arxiv.org/abs/2306.13649) | Feedback del docente sui prefissi prodotti dallo studente | Più inferenza e maggiore complessità del ciclo. [GKD in TRL](https://huggingface.co/docs/trl/gkd_trainer) richiede controllo puntuale di versione e modalità | Se lo studente resta fragile dopo un proprio errore iniziale, pur imitando bene le sequenze corrette |
| Più docenti | Punteggi o etichette distinti, specifica dei conflitti e della disponibilità | Maggior costo di gestione e rischio di accordi apparenti per errori condivisi | Solo se ciascun docente migliora un sottoinsieme diverso e misurabile |

### Primo disegno che proporrei

1. **Riferimento.** Regole e verificatori producono i risultati certi. Per le letture linguistiche non determinabili dai vincoli servono annotazioni indipendenti. Contestare un'etichetta se il risolutore ha visto informazioni che lo studente non può ricevere.
2. **Docente.** Candidato locale più capace sul compito, scelto dalle misure sullo sviluppo. Qwen3.5 4B e Gemma 4 E2B sono confronti iniziali per i profili, non docenti designati. Anche un modello più grande può perdere proprio le rettifiche. Per il recupero confrontare un riordinatore accurato con un encoder economico sullo stesso insieme autorizzato.
3. **Provenienza.** Registrare versione, template, condizioni dei pesi, generatore e verificatore. Usare soltanto output il cui impiego previsto è dimostrabile, secondo [49.2](../49-datasets-and-validation/02-fonti.md). Non assumere che gli output di Luna, Terra o Sol siano utilizzabili per addestrare pesi interni.
4. **Correzione selettiva.** Sulle sole famiglie di sviluppo chiedere al docente una proposta verificabile o la correzione di una classe precisa. Verificare con regola indipendente o annotatore. Tenere disaccordi ed esclusioni. Se si conserva solo ciò che è facile da verificare, calcolare la copertura persa per lingua e rischio.
5. **Studente.** Anzitutto una base congelata. Se la decisione di laboratorio lo permetterà, confrontare sulla stessa base SFT con etichette di dominio e SFT con contributo del docente, a pari radici e token controllati. Per distinguere effetto della quantità ed effetto del docente usare un'ulteriore variante con la stessa quantità di materiale indipendente.
6. **Decisione.** Tenere separati docente, studente senza adattamento, studente adattato e sistema finale. Misurare sia gli errori condivisi con il docente sia gli errori nuovi dello studente. Conservare il costo di generazione, controllo e rifiuto delle proposte nel conto economico.

Nessuna necessità di acquisire ragionamenti interni o trascrizioni riservate. Quando serve supervisione intermedia annotare campi osservabili come segmento d'origine, divieto, rettifica, gruppo di prove o motivo codificato di arresto. Una spiegazione plausibile non certifica la decisione.

### Esempio di trasferimento sul recupero

Per la domanda del [49.3](../49-datasets-and-validation/03-generazione.md) sono sufficienti il gruppo che identifica l'oggetto e ne prova la vendita oppure una fonte autonoma completa. Un docente che ordina coppie potrebbe preferire la fonte autonoma perché contiene tutte le parole. Usare come negativo il gruppo composto insegnerebbe allo studente un comportamento fragile al ritiro della fonte autonoma. Conservare la rilevanza di entrambe le alternative e confrontarle anche dopo un ritiro. Se il docente ha visto un identificativo che lo studente non vede, assegnare il filtro di identità al proprietario anziché distillare un punteggio irraggiungibile.

## 3. Preferenze, rinforzo e rischio di ottimizzare la cosa sbagliata

**[DPO](https://arxiv.org/abs/2305.18290).** Serve una richiesta con due risposte confrontabili, una preferita e una scartata. L'obiettivo favorisce la risposta preferita rispetto all'altra tenendo conto di una politica di riferimento. Può valere per la qualità di una domanda di chiarimento o la concisione a fatti e vincoli uguali. Se una risposta è vietata, il blocco deterministico resta obbligatorio. Un esempio di preferenza non conferisce una garanzia. Un click sulla prima opzione del pianificatore non equivale a una coppia DPO validata.

**[GRPO](https://arxiv.org/abs/2402.03300) e [implementazioni TRL](https://huggingface.co/docs/trl/grpo_trainer).** Si campionano più risposte alla stessa richiesta e si ricava un segnale relativo nel gruppo. Il costo cresce con numero e lunghezza delle risposte. Se il verificatore assegna lo stesso esito a tutte, la sola differenza relativa non separa i candidati. Se premia solo JSON valido, una risposta formalmente corretta e semanticamente povera diventa conveniente. Se premia la mancata esecuzione, il modello può astenersi sempre. Se premia il completamento dichiarato, può imparare conferme false.

Nell'eventuale laboratorio futuro verificare prima che gli stati simulati siano controllabili, che i casi ammettano più percorsi corretti e che un verificatore identifichi effetti vietati anche intermedi. I vincoli inderogabili sono condizioni di esclusione. Non ammettere che un premio per lo stile compensi un accesso indebito. La disponibilità di una funzione di verifica non rende il rinforzo la prima scelta. Se la risposta corretta è nota e breve, il supervisionato è più semplice da diagnosticare.

**Decisione attuale.** Rinviare DPO, GRPO e distillazione continua. Aprire prima la produzione verificata di proposte soltanto se esiste un errore ripetibile e il costo di etichettatura umana è rilevante. Evitare addestramento ricorsivo sulle risposte dell'assistente senza nuovi riferimenti indipendenti.

## 4. Il router è un problema diverso dall'interprete

[RouteLLM](https://arxiv.org/abs/2406.18665) e il suo [codice](https://github.com/lm-sys/RouteLLM) mostrano come apprendere una scelta fra modelli da preferenze. Per Dante una domanda sembra semplice anche quando un errore di portata può produrre una conseguenza grave. Il primo filtro deve costruire l'insieme dei candidati ammessi per capacità, destinazione, revisione, lingua, budget e tempo residuo. Se resta un solo candidato non serve apprendere una scelta.

| Esito sulla stessa famiglia e stessa vista | Informazione utile |
|---|---|
| Entrambi corretti | Preferire il percorso sostenibile secondo la politica, a parità dei vincoli |
| Solo il modello più economico corretto | Misurare i danni di un'escalation apparentemente prudente |
| Solo il più costoso corretto | Misurare dove il costo aggiuntivo recupera davvero il compito |
| Entrambi errati | Correggere il problema comune, chiarire o rinunciare. Non usare il prezzo come prova di qualità |
| Esito mancante o candidato non autorizzato | Dato non confrontabile. Preservare il limite, senza simulare la risposta mancante |

Il bersaglio interessante è il vantaggio incrementale atteso entro il perimetro ammesso. Un sistema che ha registrato esclusivamente la scelta già eseguita osserva solo uno dei due esiti. Per addestrare un selettore servono confronti appaiati rappresentativi su materiale autorizzato. Template, prezzo, quantizzazione o nuovi modelli cambiano il significato delle etichette. Tenere separate scelta preventiva, revisione successiva e fallback per indisponibilità.

**Esempio aritmetico.** Un percorso economico costa una unità, uno più forte cinque. Se si prova sempre prima l'economico e nel 30% dei casi anche il secondo, il costo medio variabile ideale è `1 + 0,30 × 5 = 2,5`. Con selezione preventiva che manda direttamente il 30% al secondo è `0,70 × 1 + 0,30 × 5 = 2,2`, più il costo del selettore. Le due politiche possono scegliere richieste diverse. Se il selettore costa 0,4 e gli esiti fossero uguali, il vantaggio economico della selezione preventiva svanirebbe. La cascata comporta anche attesa seriale e una seconda esposizione da autorizzare. Non rieseguire un effetto già emesso per supplire a una risposta incerta.

Per il primo confronto manterrei la politica esplicita di [C18](https://github.com/MattiaRubino/dante/blob/beb0127d585d2638877755d006047d4318cf5f2a/docs/architecture/ai/43-low-level-design/18-gateway.md) con capacità e limiti. Un router appreso entra solo se più modelli qualificati competono frequentemente sullo stesso compito e il guadagno netto supera quello di regole leggibili. La possibilità di piani commerciali futuri non cambia l'autorità dei controlli.
