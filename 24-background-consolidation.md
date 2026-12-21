# 24 · Quando ricordare, quando ricalcolare, quando smettere

21 dicembre 2026 · Studio documentale esterno · [Indice](README.md) · [Sintesi e decisioni aperte](26-research-decisions.md)


Il tempo di risposta percepito e il tempo di aggiornamento della memoria sono grandezze diverse. Una chat può rispondere subito e integrare più tardi un'informazione utile a lungo termine. La correzione «non usare più quel dato» ha invece effetto sul prossimo utilizzo, anche se la ricostruzione delle sintesi richiede tempo.

## 1. Comportamenti pubblicati

**OpenAI.** Nell'articolo [Dreaming, 4 giugno 2026](https://openai.com/index/chatgpt-memory-dreaming/) si distingue la scrittura durante il dialogo dalla sintesi in background di più conversazioni. Il problema descritto include l'invecchiamento dei fatti, per esempio una località utile durante un viaggio che non dovrebbe continuare a guidare suggerimenti al rientro. L'azienda riferisce una riduzione di circa cinque volte del calcolo necessario per servire quella funzione sul piano Free. Non rende pubblica una ricetta riproducibile, la frequenza per utente o il costo di un turno. La [guida utente](https://help.openai.com/en/articles/8590148-memory-in-chatgpt) va letta separatamente per il controllo della memoria.

**Anthropic.** La [guida Claude](https://support.claude.com/en/articles/11817273-use-claude-s-chat-search-and-memory-to-build-on-previous-context) distingue ricerca delle vecchie chat, sintesi generale aggiornata ogni 24 ore e sintesi separate per progetto. Una ricerca puntuale può trovare una fonte che il riepilogo non contiene. Il confine di progetto evita di trattare tutta la cronologia come un'unica biografia. Il comportamento documentato non dimostra l'uso di un particolare database o modello.

**Progetti pubblici.** [ReMe](https://github.com/agentscope-ai/ReMe/blob/02256ff185ab60c0c04fa9a37a33b758ff2ce606/docs/en/auto_memory.md) documenta un'organizzazione per sessione e giorno. [WeKnora](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/service/memory/extract.go#L254-L410) conserva avanzamento per il lavoro in coda. [Open WebUI](https://github.com/open-webui/open-webui/blob/8f8ff29b4c6e869049ccc915b2d73ab5ff3f03d4/backend/open_webui/tools/builtin.py#L1071-L1113) espone invece anche un aggiornamento esplicito fra gli strumenti. Questi percorsi possono coesistere. Nessuna fonte rende necessario un agente continuamente attivo.

## 2. Cosa conviene rendere disponibile subito

| Arriva durante la conversazione | Dipendenza immediata | Lavoro che potrebbe attendere |
|---|---|---|
| «Anzi, il pranzo è alle 13» | Invalidare l'alternativa calcolata con mezzogiorno | Aggiornare una sintesi, se utile |
| «Ricordalo per questo progetto» | Precisare oggetto, destinazione e stato della richiesta | Indicizzare la nuova nota o riorganizzare il profilo |
| «Non usarlo più» | Escludere il dato dagli usi interessati e chiarire il perimetro se necessario | Rigenerare derivati, riconciliare copie e rendere visibili eventuali limiti |
| «Quanto tempo ho nuotato?» | Consultare registrazioni attuali e copertura | Calcolare tendenze di lungo periodo |
| «Mi piacerebbe provare fotografia» | Capire se vuole parlarne, ricevere consigli o organizzarsi | Decidere se sia qualcosa di più di un interesse momentaneo |

La distinzione tra accettazione del lavoro e completamento è fondamentale. Se la richiesta è soltanto accodata, la risposta può dire che è stata presa in carico. Dichiarare già disponibile la memoria in ogni conversazione richiederebbe una garanzia più forte.

## 3. La finestra fra due aggiornamenti

Ricostruzione ragionata, senza esecuzione. Alle 09:00 una persona dice di aver comprato una fotocamera. Alle 09:01 si forma un candidato relativo all'attrezzatura. Alle 09:02 arriva «era un regalo, non considerarla fra le mie cose». Alle 09:03 finisce un lavoro avviato sulla prima versione.

- **Solo ordine di completamento.** Il risultato più lento può riportare indietro lo stato. L'ora di completamento è un pessimo indicatore della validità personale.
- **Rilettura delle sole fonti cambiate.** Riduce il lavoro medio, ma occorre conoscere anche le dipendenze. La correzione è un nuovo messaggio, la prima frase non è stata modificata.
- **Sintesi ricostruita dalle fonti autorizzate.** Può eliminare una catena di errori. Rileggere tutto costa e può reintrodurre elementi esclusi se non si propagano le restrizioni.
- **Stato recente sovrapposto alla sintesi.** Fino al consolidamento si applicano le correzioni successive al punto raggiunto dal riepilogo. La precedenza va risolta anche quando si riapre un altro ramo o dispositivo. Una citazione della vecchia frase non la ripristina.

Nel [repository WeKnora](https://github.com/Tencent/WeKnora/blob/3b7f18c988802a65b27a2dbecc6df4bb3122e087/internal/application/repository/memory_lifecycle.go#L31-L50) il rifiuto viene ricontrollato durante la transazione. Questo è un esempio concreto di difesa contro risultati tardivi. La regola di prodotto, la durata del marcatore e il trattamento dei derivati richiedono comunque decisioni proprie.

## 4. Economie e costi nascosti

| Cadenza | Vantaggio | Costo o distorsione |
|---|---|---|
| Ogni turno | Aggiornamento immediato | Analisi ripetuta di saluti, correzioni ed eventi effimeri |
| Fine segmento | Più contesto per distinguere battute e rettifiche | La fine può essere indefinita in una chat sempre aperta |
| Periodica | Aggregazione e carico distribuibile | Lavoro inutile su profili inattivi e ritardo visibile |
| Evento significativo | Poco lavoro in assenza di cambiamenti | Un selettore incompleto può saltare informazioni |
| Prima del prossimo uso | Evita consolidamenti mai richiesti | Aumenta il tempo dell'interazione futura |

Per confrontare le opzioni distinguere costo di lettura, selezione, estrazione, confronto con memoria corrente, indicizzazione, ricostruzione dopo correzioni e recupero futuro. Il costo di un selettore conviene soltanto se il lavoro evitato e la qualità conservata lo giustificano. Il batching abbatte le ripetizioni ma amplifica il perimetro da riesaminare quando una sorgente viene revocata. Il [capitolo 16](16-ai-economics.md) tratta le alternative economiche generali. Nessuna tariffa o frequenza viene fissata qui.
